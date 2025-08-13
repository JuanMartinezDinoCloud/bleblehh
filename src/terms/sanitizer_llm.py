from __future__ import annotations

import logging
from typing import Dict, List
from datetime import datetime, timezone

from llm.bedrock_client import BedrockLLMClient

from .models import (
    CanonicalTerm,
    RawTermIn,
    TermRecord,
    TermStatus,
    TermType,
    make_term_id,
)
from .terms_catalog_client import TermsCatalogClient

log = logging.getLogger(__name__)


class LLMSanitizer:
    """Catalog-first term sanitizer with Bedrock LLM fallback."""

    CONFIDENCE_THRESHOLD: float = 0.80

    def __init__(
        self,
        catalog_client: TermsCatalogClient,
        llm_client: BedrockLLMClient | None = None,
        *,
        confidence_threshold: float = 0.80,
    ) -> None:
        self._catalog = catalog_client
        # If no LLM client is provided, create a real BedrockLLMClient by default.
        # This allows tests to patch the real client.
        self._llm = llm_client or BedrockLLMClient()
        self.CONFIDENCE_THRESHOLD = confidence_threshold

    @staticmethod
    def _norm(s: str) -> str:
        return s.strip().lower()

    def sanitize_terms(self, terms: List[RawTermIn]) -> List[CanonicalTerm]:
        if not terms:
            return []

        out: List[CanonicalTerm] = []
        stats = {
            "hits": 0, "misses": 0, "approved": 0, "low_conf": 0,
            "sum_conf": 0.0, "n_conf": 0,
        }

        # 1) Batch hits from catalog
        hits: Dict[tuple[str, str], TermRecord] = self._catalog.batch_lookup_by_raw_type(terms)

        for t in terms:
            key = (self._norm(t.raw), t.term_type.value)
            rec = hits.get(key)
            if rec is not None:
                indexed = rec.indexed_at or rec.updated_at
                out.append(
                    CanonicalTerm(
                        term_id=rec.term_id, canonical=rec.canonical,
                        type=rec.type, confidence=rec.confidence or 1.0,
                        indexed_at=indexed,
                    )
                )
                stats["hits"] += 1
                stats["sum_conf"] += rec.confidence or 1.0
                stats["n_conf"] += 1
                continue

            # 2) Miss → Bedrock LLM
            llm_resp = self._llm.sanitize(t.raw, t.term_type.value, t.industries or [])
            log.debug("LLM response for %s: %s", t.raw, llm_resp)
            stats["misses"] += 1

            canonical = llm_resp.get("canonical", t.raw).strip()
            validated_type = llm_resp.get("validated_type", t.term_type.value)
            confidence = float(llm_resp.get("confidence", 0.0))
            synonyms = list(llm_resp.get("synonyms", []))
            if t.raw not in synonyms:
                synonyms.insert(0, t.raw)
            industries = list(llm_resp.get("industries", t.industries or []))

            # 3) Validate type and confidence
            try:
                vt = TermType(validated_type)
            except ValueError:
                log.debug("sanitizer: unknown validated_type from LLM; dropping term",
                          extra={"raw": t.raw, "llm_validated_type": validated_type})
                stats["low_conf"] += 1
                continue

            if vt != t.term_type or confidence < self.CONFIDENCE_THRESHOLD:
                log.debug("sanitizer: drop term due to type/conf",
                          extra={"raw": t.raw, "confidence": confidence})
                stats["low_conf"] += 1
                continue

            # 4) Build canonical/record, upsert
            term_id = make_term_id(canonical, vt)
            indexed_ts = datetime.now(timezone.utc)
            canonical_term = CanonicalTerm(
                term_id=term_id, canonical=canonical, type=vt,
                confidence=confidence, indexed_at=indexed_ts,
            )

            record = TermRecord.from_canonical(
                canonical_term, synonyms=synonyms, industries=industries,
                status=TermStatus.APPROVED, method="llm", indexed_at=indexed_ts,
            )
            self._catalog.put(record)

            out.append(canonical_term)
            stats["approved"] += 1
            stats["sum_conf"] += confidence
            stats["n_conf"] += 1

        # --- Deduplicate canonical terms by term_id ---
        deduped: List[CanonicalTerm] = []
        seen_ids: set[str] = set()
        for ct in out:
            if ct.term_id not in seen_ids:
                deduped.append(ct)
                seen_ids.add(ct.term_id)
        out = deduped

        avg_conf = (stats["sum_conf"] / stats["n_conf"]) if stats["n_conf"] else 0.0
        log.info(
            "sanitizer_stats hits=%d misses=%d approved=%d low_conf=%d avg_conf=%.3f",
            stats["hits"], stats["misses"], stats["approved"],
            stats["low_conf"], avg_conf,
        )
        return out