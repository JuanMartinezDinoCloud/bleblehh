from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from enum import StrEnum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


# -------------------------
# Enums
# -------------------------
class TermType(StrEnum):
    OCCUPATION = "occupation"
    TECHNOLOGIES = "technologies"
    CERTIFICATION = "certification"
    SOFT_SKILLS = "soft_skills"
    MANAGEMENT_LEVEL = "management_level"
    INDUSTRY = "industry"
    LICENSE = "license"
    OTHER = "other"
    EDUCATION_DEGREE = "education_degree"


class TermStatus(StrEnum):
    APPROVED = "approved"
    PENDING_REVIEW = "pending_review"


# -------------------------
# Helpers
# -------------------------
_DEF_SALT = b"bleblubla-v1"


def make_term_id(canonical: str, term_type: TermType) -> str:
    """Create a deterministic, compact id from canonical+type.

    We keep it stable across environments. The prefix helps quick visual grouping.
    """
    h = hashlib.sha1()
    h.update(_DEF_SALT)
    h.update(term_type.value.encode("utf-8"))
    h.update(b"|")
    h.update(canonical.strip().lower().encode("utf-8"))
    digest = h.hexdigest()[:16]
    prefix = {
        TermType.OCCUPATION: "occ",
        TermType.TECHNOLOGIES: "tech",
        TermType.CERTIFICATION: "cert",
        TermType.SOFT_SKILLS: "soft",
        TermType.MANAGEMENT_LEVEL: "mgmt",
        TermType.INDUSTRY: "ind",
        TermType.LICENSE: "lic",
        TermType.EDUCATION_DEGREE: "edu",
        # Default "term" is used for truly unknown types
    }.get(term_type, "term")
    return f"{prefix}-{digest}"


# -------------------------
# Models
# -------------------------
class RawTermIn(BaseModel):
    """Incoming raw term, as captured at the edges of the system.

    `industries` provides context to disambiguate acronyms.
    """

    raw: str = Field(min_length=1)
    term_type: TermType
    industries: Optional[List[str]] = None

    @field_validator("raw")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()


class CanonicalTerm(BaseModel):
    term_id: str
    canonical: str
    type: TermType
    level: Optional[str] = None
    years_experience: Optional[int] = None
    last_date_used: Optional[datetime] = None
    dont_match: Optional[bool] = None
    want_to_learn: Optional[bool] = None
    confidence: float = 1.0
    indexed_at: Optional[datetime] = None

    @field_validator("confidence")
    @classmethod
    def _conf_ok(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        return v


class TermRecord(BaseModel):
    term_id: str
    canonical: str
    type: TermType
    synonyms: List[str] = Field(default_factory=list)
    industries: List[str] = Field(default_factory=list)
    status: TermStatus = TermStatus.PENDING_REVIEW
    confidence: float = 0.0
    method: str = "llm"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    indexed_at: Optional[datetime] = None

    @field_validator("confidence")
    @classmethod
    def _conf_ok(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        return v

    @classmethod
    def from_canonical(
        cls,
        ct: CanonicalTerm,
        *,
        synonyms: Optional[List[str]] = None,
        industries: Optional[List[str]] = None,
        status: TermStatus = TermStatus.APPROVED,
        method: str = "llm",
        indexed_at: Optional[datetime] = None,
    ) -> "TermRecord":
        return cls(
            term_id=ct.term_id,
            canonical=ct.canonical,
            type=ct.type,
            synonyms=list(synonyms or []),
            industries=list(industries or []),
            status=status,
            confidence=ct.confidence,
            method=method,
            indexed_at=indexed_at,
        )
