"""
Unit-tests for LLMSanitizer.

We stub out:
* TermsCatalogClient – in-memory store
* BedrockLLMClient  – returns canned JSON payloads
No AWS calls are made.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence

from terms.models import RawTermIn, TermRecord, TermStatus, TermType
from terms.sanitizer_llm import LLMSanitizer
import pytest

# --------------------------------------------------------------------------- #
# Minimal fakes
# --------------------------------------------------------------------------- #

class FakeCatalog:
    """Mimics just the methods used by the sanitizer."""

    def __init__(self) -> None:
        self._store: Dict[tuple[str, str], TermRecord] = {}

    def put(self, record: TermRecord) -> None:
        key = (record.canonical.lower(), record.type.value)
        self._store[key] = record
        for alt in record.synonyms:
            self._store[(alt.lower(), record.type.value)] = record

    def batch_lookup_by_raw_type(self, terms: List[RawTermIn]) -> Dict[tuple[str, str], TermRecord]:
        results: Dict[tuple[str, str], TermRecord] = {}
        for t in terms:
            k = (t.raw.strip().lower(), t.term_type.value)
            rec = self._store.get(k)
            if rec is not None:
                results[k] = rec
        return results


class FakeLLM:
    """Return a configurable response per raw term."""

    def __init__(self, mapping: Dict[str, Dict[str, Any]]) -> None:
        self._mapping = mapping

    def sanitize(
        self, raw: str, term_type: str, industries: Sequence[str] | None = None
    ) -> Dict[str, Any]:
        return self._mapping.get(raw, {})

# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #

@pytest.fixture
def catalog():
    """Provides a clean FakeCatalog instance for each test."""
    return FakeCatalog()


def test_catalog_hit_skips_llm(catalog):
    """If the term is already approved in the catalog, the LLM should not be called."""
    record = TermRecord(
        term_id="occ_python_dev",
        canonical="Python Developer",
        type=TermType.OCCUPATION,
        synonyms=["Python Dev"],
        confidence=0.99,
        status=TermStatus.APPROVED,
        method="llm",
    )
    catalog.put(record)

    llm_calls = {"count": 0}

    class CountLLM:
        def sanitize(self, *args, **kwargs):
            llm_calls["count"] += 1
            return {}

    sanitizer = LLMSanitizer(catalog, CountLLM())
    result = sanitizer.sanitize_terms([RawTermIn(raw="Python Dev", term_type=TermType.OCCUPATION)])

    assert len(result) == 1
    assert result[0].canonical == "Python Developer"
    assert llm_calls["count"] == 0


def test_llm_high_confidence_upserts_to_catalog(catalog):
    """A high-confidence LLM response for a new term should upsert it to the catalog."""
    llm_resp = {
        "canonical": "Amazon Web Services",
        "validated_type": "technologies",
        "synonyms": ["AWS"],
        "industries": ["cloud"],
        "confidence": 0.92,
    }
    llm = FakeLLM({"AWS": llm_resp})
    sanitizer = LLMSanitizer(catalog, llm)

    result = sanitizer.sanitize_terms([RawTermIn(raw="AWS", term_type=TermType.TECHNOLOGIES)])

    assert len(result) == 1
    assert result[0].canonical == "Amazon Web Services"
    assert ("amazon web services", "technologies") in catalog._store


def test_llm_low_confidence_drops_term(catalog):
    """A low-confidence LLM response should be discarded and not returned."""
    llm_resp = {
        "canonical": "Weird Term",
        "validated_type": "technologies",
        "synonyms": [],
        "industries": [],
        "confidence": 0.45,
    }
    llm = FakeLLM({"Weird": llm_resp})
    sanitizer = LLMSanitizer(catalog, llm)

    result = sanitizer.sanitize_terms([RawTermIn(raw="Weird", term_type=TermType.TECHNOLOGIES)])

    assert result == []