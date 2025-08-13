"""
Tests for the embed_and_index Lambda.

These tests focus on:
  * Record extraction for different supported event formats
  * Processing of single INSERT / MODIFY / REMOVE records
  * End-to-end lambda_handler happy path (with mocked dependencies)
  * Error handling (e.g. missing env vars, failing pipeline)

External AWS calls (STS, CloudWatch) and heavy components (Bedrock, OpenSearch)
are mocked to keep the tests fast and deterministic.
"""

from __future__ import annotations
import json
from types import SimpleNamespace
from typing import Any, Dict, List
import pytest
from tests.fixtures.sample_data import SAMPLE_CANDIDATES, SAMPLE_JOB_POSTINGS

# --------------------------------------------------------------------------------------
# Fixtures & helpers
# --------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def set_env(monkeypatch):
    """Ensure required env vars are present for each test."""
    monkeypatch.setenv("OPENSEARCH_HOST", "dummy-host")
    monkeypatch.setenv("INDEX_NAME", "test-index")
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.setenv("LOG_LEVEL", "INFO")


@pytest.fixture(autouse=True)
def stub_boto3(monkeypatch):
    """
    Patch boto3.client used inside the lambda to avoid real AWS calls.

    - sts.get_caller_identity()
    - cloudwatch.put_metric_data()
    """

    class DummySTS:
        def get_caller_identity(self):
            return {
                "Account": "000000000000",
                "UserId": "TESTUSERID",
                "Arn": "arn:aws:iam::000000000000:user/test",
            }

    class DummyCloudWatch:
        def put_metric_data(self, **kwargs):
            return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def client(service_name=None, name=None, region_name=None, **kwargs):
        svc = service_name or name
        if svc == "sts":
            return DummySTS()
        if svc == "cloudwatch":
            return DummyCloudWatch()
        return SimpleNamespace()

    monkeypatch.setattr("boto3.client", client)


@pytest.fixture
def lambda_module(monkeypatch):
    """
    Import the lambda_function module *after* monkeypatching boto3 & env vars
    so that import-time side-effects (STS call) are safe.
    """
    # Lazy import inside fixture so patches are active
    from lambdas.embed_and_index import lambda_function  # type: ignore

    return lambda_function

def _create_neptune_event(event_name: str, entity_data: dict, label: str) -> dict:
    return {
        "eventSource": "neptune.amazonaws.com",
        "eventName": event_name,
        "data": {
            "id": entity_data["id"],
            "label": label,
            "properties": entity_data,
        },
    }

@pytest.fixture
def mock_pipeline(monkeypatch, lambda_module):
    """Mock the EmbeddingsPipeline returned by get_embeddings_pipeline()."""

    class MockPipeline:
        def __init__(self):
            self.deleted: List[str] = []
            self.processed: List[str] = []

        def process_entity(self, *args, **kwargs) -> bool:  # type: ignore[override]
            """Mocked process_entity accepting both positional and keyword args."""
            # Support call style: process_entity(entity_type, entity_data, ...) OR named kwargs
            if kwargs:
                entity_type = kwargs.get("entity_type")
                entity_data = kwargs.get("entity_data", {})
            else:
                # Fallback to positional order (entity_type, entity_data)
                entity_type, entity_data = args[:2]
            self.processed.append(f"{entity_type}:{entity_data.get('id')}")
            return True

        def delete_entity(self, entity_id: str) -> bool:
            self.deleted.append(entity_id)
            return True

    mp = MockPipeline()
    monkeypatch.setattr(lambda_module, "get_embeddings_pipeline", lambda *args, **kwargs: mp)
    return mp


@pytest.fixture
def mock_transformer(monkeypatch, lambda_module):
    """Mock the Neptune transformer returned by get_neptune_transformer()."""

    class MockTransformer:
        def transform_candidate(self, props: Dict[str, Any]) -> Dict[str, Any]:
            return {
                "name": props.get("name", "Unknown"),
                "title": props.get("title", "Unknown"),
                "skills": props.get("skills", []),
                "experience_years": props.get("experience_years", 0),
                "location": props.get("location", "NA"),
            }

        def transform_job_posting(self, props: Dict[str, Any]) -> Dict[str, Any]:
            return {
                "title": props.get("title", "Unknown Job"),
                "company_name": props.get("company_name", "ACME"),
                "skills_required": props.get("skills_required", []),
                "experience_level": props.get("experience_level", "mid"),
                "location": props.get("location", "NA"),
            }

    mt = MockTransformer()
    monkeypatch.setattr(lambda_module, "get_neptune_transformer", lambda: mt)
    return mt


# --------------------------------------------------------------------------------------
# Tests: record extraction
# --------------------------------------------------------------------------------------


def test_extract_records_from_sqs(lambda_module):
    inner_event = {
        "eventSource": "neptune.amazonaws.com",
        "eventName": "INSERT",
        "data": {"id": "cand-1", "label": "Candidate", "properties": {"name": "Alice"}},
    }
    sqs_event = {"Records": [{"body": json.dumps(inner_event)}]}

    records = lambda_module.extract_records_from_event(sqs_event)
    assert len(records) == 1
    assert records[0]["data"]["id"] == "cand-1"


def test_extract_records_direct_neptune(lambda_module):
    neptune_event = {
        "eventSource": "neptune.amazonaws.com",
        "eventName": "INSERT",
        "data": {"id": "job-1", "label": "JobPosting", "properties": {"title": "Python Dev"}},
    }
    records = lambda_module.extract_records_from_event(neptune_event)
    assert len(records) == 1
    assert records[0]["data"]["id"] == "job-1"


def test_extract_records_test_wrapper(lambda_module):
    test_event = {
        "test_records": [
            {
                "eventSource": "neptune.amazonaws.com",
                "eventName": "MODIFY",
                "data": {"id": "cand-2", "label": "Candidate", "properties": {}},
            }
        ]
    }
    records = lambda_module.extract_records_from_event(test_event)
    assert len(records) == 1
    assert records[0]["data"]["id"] == "cand-2"


# --------------------------------------------------------------------------------------
# Tests: single record processing
# --------------------------------------------------------------------------------------


def test_process_single_record_insert_candidate(lambda_module, mock_pipeline, mock_transformer):
    candidate = SAMPLE_CANDIDATES[0]
    record = _create_neptune_event("INSERT", candidate, "Candidate")

    result = lambda_module.process_single_record(record, mock_transformer, mock_pipeline)
    assert result["success"] is True
    assert result["entity_id"] == candidate["id"]
    assert candidate["id"] in "".join(mock_pipeline.processed)


def test_process_single_record_insert_job(lambda_module, mock_pipeline, mock_transformer):
    job = SAMPLE_JOB_POSTINGS[0]
    record = _create_neptune_event("INSERT", job, "JobPosting")

    result = lambda_module.process_single_record(record, mock_transformer, mock_pipeline)
    assert result["success"] is True
    assert result["entity_type"] == "job_posting"
    assert any(f"job_posting:{job['id']}" in p for p in mock_pipeline.processed)


def test_process_single_record_delete(lambda_module, mock_pipeline, mock_transformer):
    record = {
        "eventName": "REMOVE",
        "data": {"id": "cand-999", "label": "Candidate", "properties": {}},
    }
    result = lambda_module.process_single_record(record, mock_transformer, mock_pipeline)
    assert result["success"] is True
    assert result["operation"] == "delete"
    assert "cand-999" in mock_pipeline.deleted


def test_process_single_record_invalid_type(lambda_module, mock_pipeline, mock_transformer):
    record = {
        "eventSource": "neptune.amazonaws.com",
        "eventName": "INSERT",
        "data": {"id": "x-1", "label": "UnsupportedEntity", "properties": {}},
    }

    result = lambda_module.process_single_record(record, mock_transformer, mock_pipeline)
    assert result["success"] is False
    assert "Unsupported entity type" in result["error"]


# --------------------------------------------------------------------------------------
# Tests: lambda_handler
# --------------------------------------------------------------------------------------


def test_lambda_handler_success(lambda_module, monkeypatch, mock_pipeline, mock_transformer):
    event = {
        "test_records": [
            {
                "eventSource": "neptune.amazonaws.com",
                "eventName": "INSERT",
                "data": {
                    "id": "cand-1",
                    "label": "Candidate",
                    "properties": {"name": "Alice", "skills": ["Python"]},
                },
            },
            {
                "eventSource": "neptune.amazonaws.com",
                "eventName": "REMOVE",
                "data": {"id": "cand-2", "label": "Candidate", "properties": {}},
            },
        ]
    }

    response = lambda_module.lambda_handler(event, context={})
    assert response["statusCode"] == 200
    assert response["metadata"]["total_records"] == 2
    assert response["metadata"]["successful_records"] == 2


def test_lambda_handler_partial_failure(
    lambda_module, mock_pipeline, mock_transformer, monkeypatch
):
    """
    Force a failure on one record by making pipeline.process_entity return False.
    """
    original_process = mock_pipeline.process_entity

    def failing_process(*args, **kwargs):  # type: ignore
        entity_data = kwargs.get("entity_data") if kwargs else args[1]
        if entity_data.get("id") == "cand-bad":
            return False
        return original_process(*args, **kwargs)

    mock_pipeline.process_entity = failing_process  # type: ignore

    event = {
        "test_records": [
            {
                "eventSource": "neptune.amazonaws.com",
                "eventName": "INSERT",
                "data": {
                    "id": "cand-ok",
                    "label": "Candidate",
                    "properties": {"name": "Ok", "skills": ["AWS"]},
                },
            },
            {
                "eventSource": "neptune.amazonaws.com",
                "eventName": "INSERT",
                "data": {
                    "id": "cand-bad",
                    "label": "Candidate",
                    "properties": {"name": "Bad", "skills": ["None"]},
                },
            },
        ]
    }

    response = lambda_module.lambda_handler(event, context={})
    assert response["statusCode"] == 207
    assert response["metadata"]["successful_records"] == 1
    assert response["metadata"]["failed_records"] == 1


def test_lambda_handler_missing_env(monkeypatch):
    """
    Remove required env vars and verify lambda returns 500.
    """
    # Remove env vars
    monkeypatch.delenv("OPENSEARCH_HOST", raising=False)
    monkeypatch.delenv("INDEX_NAME", raising=False)

    from lambdas.embed_and_index import lambda_function as fresh_module

    response = fresh_module.lambda_handler({"test_records": []}, context={})
    assert response["statusCode"] == 500
    assert "environment variables must be set" in response["message"]


def test_lambda_handler_no_records(lambda_module):
    response = lambda_module.lambda_handler({}, context={})
    assert response["statusCode"] == 200
    assert response["message"] == "No records to process"
    assert response["results"] == []
