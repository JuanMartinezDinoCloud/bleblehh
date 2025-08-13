import re
from datetime import datetime, timezone

import pytest

from terms import (
    CanonicalTerm,
    TermRecord,
    TermStatus,
    TermType,
    make_term_id,
)


def test_make_term_id_is_deterministic():
    t1 = make_term_id("Python", TermType.TECHNOLOGIES)
    t2 = make_term_id("python", TermType.TECHNOLOGIES)
    assert t1 == t2
    assert t1.startswith("tech-")
    # 16 hex chars after the prefix
    assert re.match(r"^tech-[0-9a-f]{16}$", t1)


def test_canonical_term_and_record_roundtrip():
    canon = CanonicalTerm(
        term_id=make_term_id("Data Engineering", TermType.OCCUPATION),
        canonical="Data Engineering",
        type=TermType.OCCUPATION,
        confidence=0.92,
    )
    record = TermRecord.from_canonical(
        canon, synonyms=["Data Engineer"], industries=["software"], method="llm"
    )

    assert record.term_id == canon.term_id
    assert record.canonical == "Data Engineering"
    assert record.type == TermType.OCCUPATION
    assert record.confidence == pytest.approx(0.92)
    assert record.status == TermStatus.APPROVED
    assert "Data Engineer" in record.synonyms
    assert isinstance(record.created_at, datetime)
    assert record.created_at.tzinfo == timezone.utc


def test_confidence_bounds_validation():
    with pytest.raises(ValueError):
        CanonicalTerm(term_id="x", canonical="X", type=TermType.OTHER, confidence=1.1)
    with pytest.raises(ValueError):
        TermRecord(
            term_id="other-deadbeefdeadbe",
            canonical="X",
            type=TermType.OTHER,
            confidence=-0.1,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
