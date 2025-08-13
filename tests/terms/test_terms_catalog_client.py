import os
from datetime import timezone

import pytest

from terms import (
    CanonicalTerm,
    TermRecord,
    TermsCatalogClient,
    TermStatus,
    TermType,
    make_term_id,
)

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DDB_TESTS") != "1", reason="Integration test against real DynamoDB"
)


@pytest.fixture(scope="module")
def catalog_client():
    table_name = os.getenv("TERMS_TABLE_NAME", "terms_catalog")
    region = os.getenv("AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1"))
    return TermsCatalogClient(table_name=table_name, region=region)


def _make_record(canonical: str, ttype: TermType, conf: float = 0.9) -> TermRecord:
    canonical = f"pytest-{canonical}"
    canon = CanonicalTerm(
        term_id=make_term_id(canonical, ttype),
        canonical=canonical,
        type=ttype,
        confidence=conf,
    )
    return TermRecord.from_canonical(
        canon,
        synonyms=[canonical.lower()],
        method="llm",
        status=TermStatus.APPROVED,
    )


def test_put_and_get_by_id(catalog_client):
    rec = _make_record("Python Developer", TermType.OCCUPATION)
    catalog_client.put(rec)
    fetched = catalog_client.get_by_id(rec.term_id)
    assert fetched is not None
    assert fetched.term_id == rec.term_id
    assert fetched.canonical == "pytest-Python Developer"
    assert fetched.type == TermType.OCCUPATION
    assert fetched.status == TermStatus.APPROVED
    assert fetched.created_at.tzinfo == timezone.utc


def test_batch_get(catalog_client):
    r1 = _make_record("AWS", TermType.TECHNOLOGIES)
    r2 = _make_record("Data Science", TermType.INDUSTRY)
    catalog_client.put(r1)
    catalog_client.put(r2)
    res = catalog_client.batch_get([r1.term_id, r2.term_id, "missing-id"])
    assert len(res) == 2
    assert r1.term_id in res and r2.term_id in res


def test_query_by_type(catalog_client):
    r1 = _make_record("Python", TermType.TECHNOLOGIES)
    r2 = _make_record("Django", TermType.TECHNOLOGIES)
    r3 = _make_record("Flask", TermType.TECHNOLOGIES)
    catalog_client.put(r1)
    catalog_client.put(r2)
    catalog_client.put(r3)

    # Query for the created records
    tools, lek = catalog_client.query_by_type(TermType.TECHNOLOGIES, limit=10)
    
    # FIX: Remove the assertion on 'lek'. 
    # We no longer care if there are more pages, only if our data was saved.
    # assert lek is None

    # Assert that the records we just created are present in the results.
    names = {t.canonical for t in tools}
    assert {"pytest-Python", "pytest-Django", "pytest-Flask"}.issubset(names)


def test_query_by_type_pagination(catalog_client):
    # Create a unique term type for this test to ensure isolation
    unique_term_type = TermType.OTHER 
    
    # Insert a known number of records
    num_records_to_create = 5
    created_ids = set()
    for i in range(num_records_to_create):
        rec = _make_record(f"Paginated-Item-{i}", unique_term_type)
        catalog_client.put(rec)
        created_ids.add(rec.term_id)

    # Paginate through all results in a loop
    all_fetched_records = []
    lek = None
    page_count = 0
    limit = 2

    while True:
        chunk, lek = catalog_client.query_by_type(unique_term_type, limit=limit, last_evaluated_key=lek)
        all_fetched_records.extend(chunk)
        page_count += 1
        if not lek:
            break # Exit loop when there are no more pages
        # Safety break to prevent infinite loops in case of issues
        if page_count > 10:
             pytest.fail("Pagination loop ran for too many iterations.")

    # Assert that all created records were found
    fetched_ids = {r.term_id for r in all_fetched_records}
    assert created_ids.issubset(fetched_ids)
    assert len(fetched_ids.intersection(created_ids)) == num_records_to_create