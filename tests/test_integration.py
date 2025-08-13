"""
Integration tests for BleBluBla GenAI pipeline.
These tests require actual AWS services and credentials.
"""
import boto3
import botocore
import pytest
import os
import time

# --- FIX: Mark all tests in this file as integration tests ---
pytestmark = pytest.mark.integration

# --- Skip module if AWS credentials are not available ---
try:
    boto3.client("sts").get_caller_identity()
except botocore.exceptions.BotoCoreError:
    pytest.skip("AWS credentials not configured – skipping integration tests", allow_module_level=True)

# --- Load environment variables and skip if OpenSearch host is missing ---
if not os.getenv("OPENSEARCH_HOST"):
    from pathlib import Path
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.exists():
        with env_file.open() as fp:
            for line in fp:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                os.environ.setdefault(k.strip(), v)

if not os.getenv("OPENSEARCH_HOST"):
    pytest.skip("OPENSEARCH_HOST environment variable not set – skipping integration tests", allow_module_level=True)

# --- Import project components and test data ---
from embeddings import EmbeddingsPipeline
from embeddings.opensearch_client import OpenSearchVectorClient
from tests.fixtures.sample_data import SAMPLE_CANDIDATES, SAMPLE_JOB_POSTINGS

# --- Helper Functions ---

def wait_for_searchable(search_func, expected_id, max_wait_seconds=20, interval_seconds=2):
    """Waits for a document to become searchable in OpenSearch."""
    start_time = time.time()
    while time.time() - start_time < max_wait_seconds:
        print(f"Attempting to find entity {expected_id}...")
        try:
            results = search_func()
            found_ids = [r.get("id") or r.get("entity_id") for r in results]
            if expected_id in found_ids:
                print(f"Entity {expected_id} found!")
                return results
        except Exception as e:
            print(f"Search function failed with error: {e}. Retrying...")
        time.sleep(interval_seconds)
    raise AssertionError(f"Entity '{expected_id}' was not found after {max_wait_seconds} seconds.")

@pytest.fixture(scope="session", autouse=True)
def cleanup_indices(request):
    """After the suite, delete any test indices created."""
    host = os.getenv("OPENSEARCH_HOST")
    region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    if not host:
        return
    client = OpenSearchVectorClient(host=host, region=region)
    def fin():
        try:
            all_indices = client.client.indices.get(index="*").keys()
            for idx in all_indices:
                if idx.startswith("bleblubla-simple-test-") or idx.startswith("test-docs-") or idx.startswith("test-integration-"):
                    client.delete_index(idx)
        except Exception:
            pass
    request.addfinalizer(fin)

# --- Test Classes ---

class TestPipelineIntegration:
    """Integration tests for the complete pipeline with real AWS services."""

    @pytest.fixture(scope="class")
    def real_pipeline(self, request):
        """Create a pipeline instance for the test class."""
        pipeline = EmbeddingsPipeline(
            opensearch_host=os.getenv("OPENSEARCH_HOST"),
            region=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )
        def teardown():
            for idx in pipeline.get_pipeline_stats().get("indices", []):
                pipeline.opensearch_client.delete_index(idx)
        request.addfinalizer(teardown)
        return pipeline

    def test_pipeline_health_check(self, real_pipeline):
        """Test that all pipeline components are healthy."""
        assert real_pipeline.opensearch_client.health_check(), "OpenSearch cluster is not healthy"
        model_info = real_pipeline.embedding_client.get_model_info()
        assert model_info["model_id"].startswith("amazon.titan-embed-text-v2")
        assert model_info["embedding_dimension"] == 1024

    def test_setup_indices(self, real_pipeline):
        """Test index creation in OpenSearch."""
        results = real_pipeline.setup_indices()
        for index_name, created in results.items():
            assert isinstance(created, bool)
        stats = real_pipeline.get_pipeline_stats()
        assert "indices" in stats and len(stats["indices"]) > 0

    def test_single_entity_processing(self, real_pipeline):
        """Test processing a single entity end-to-end using sample_data."""
        candidate = SAMPLE_CANDIDATES[0].copy()
        candidate["id"] = f"integration-test-{int(time.time())}"
        result = real_pipeline.process_entity("candidate", candidate)
        assert result["success"], f"Processing failed: {result.get('error')}"
        assert result["entity_id"] == candidate["id"]
        assert len(result["steps_completed"]) == 4
        assert result["metrics"]["text_length"] > 0
        assert result["metrics"]["embedding_dimension"] == 1024

    def test_batch_processing(self, real_pipeline):
        """Test batch processing using sample_data."""
        timestamp = int(time.time())
        test_entities = []
        # Create unique test entities from sample data
        for i, candidate in enumerate(SAMPLE_CANDIDATES[:2]):
            test_candidate = candidate.copy()
            test_candidate["id"] = f"integration-batch-candidate-{timestamp}-{i}"
            test_entities.append(("candidate", test_candidate))
        for i, job in enumerate(SAMPLE_JOB_POSTINGS[:1]):
            test_job = job.copy()
            test_job["id"] = f"integration-batch-job-{timestamp}-{i}"
            test_entities.append(("job_posting", test_job))
        
        batch_result = real_pipeline.process_batch(test_entities)
        assert batch_result["total_entities"] == 3
        assert batch_result["successful"] > 0
        assert batch_result["summary"]["success_rate_percent"] >= 66.7

    def test_end_to_end_matching(self, real_pipeline):
        """Test candidate-job matching workflow using sample_data."""
        timestamp = int(time.time())
        # Process a candidate
        test_candidate = SAMPLE_CANDIDATES[0].copy()
        test_candidate["id"] = f"e2e-candidate-{timestamp}"
        assert real_pipeline.process_entity("candidate", test_candidate)["success"]
        # Process a job
        test_job = SAMPLE_JOB_POSTINGS[0].copy()
        test_job["id"] = f"e2e-job-{timestamp}"
        assert real_pipeline.process_entity("job_posting", test_job)["success"]

        time.sleep(3) # Wait for indexing

        # Search for candidates matching the job
        matching_candidates = real_pipeline.search_similar(
            query_text=test_job["description"], entity_type="candidate", k=5, min_score=0.1
        )
        # Search for jobs matching the candidate
        candidate_text = real_pipeline.text_builder.build_candidate_text(test_candidate)
        matching_jobs = real_pipeline.search_similar(
            query_text=candidate_text, entity_type="job_posting", k=5, min_score=0.1
        )
        assert isinstance(matching_candidates, list)
        assert isinstance(matching_jobs, list)
        if matching_candidates:
            print(f"Top candidate match score: {matching_candidates[0]['score']:.4f}")
        if matching_jobs:
            print(f"Top job match score: {matching_jobs[0]['score']:.4f}")

class TestOpenSearchIntegration:
    """Integration tests specifically for OpenSearch operations."""

    @pytest.fixture
    def opensearch_client(self):
        """Create real OpenSearch client."""
        from embeddings.opensearch_client import OpenSearchVectorClient

        opensearch_host = os.getenv("OPENSEARCH_HOST")
        if not opensearch_host:
            pytest.skip("OPENSEARCH_HOST environment variable not set")

        return OpenSearchVectorClient(
            host=opensearch_host, region=os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )

    def test_index_operations(self, opensearch_client):
        """Test OpenSearch index creation and management."""
        test_index = f"test-integration-{int(time.time())}"

        # Test index creation
        index_config = {
            "settings": {"number_of_shards": 1, "number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "id": {"type": "keyword"},
                    "text": {"type": "text"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": 1024,
                        "index": True,
                        "similarity": "cosine",
                    },
                }
            },
        }

        created = opensearch_client.create_index(test_index, index_config)
        assert created, "Failed to create test index"

        # Test index stats
        stats = opensearch_client.get_index_stats(test_index)
        assert "document_count" in stats
        assert stats["document_count"] == 0  # New index should be empty

    @pytest.mark.skip(reason="Search functionality deferred to Phase 3")
    def test_document_operations(self, opensearch_client):
        """Test document CRUD operations."""
        test_index = f"test-docs-{int(time.time())}"

        # Create index first
        index_config = {
            "settings": {"number_of_shards": 1, "number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "id": {"type": "keyword"},
                    "entity_type": {"type": "keyword"},
                    "text_content": {"type": "text"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": 1024,
                        "index": True,
                        "similarity": "cosine",
                    },
                    "metadata": {"type": "object"},
                    "indexed_at": {"type": "date"},
                }
            },
        }

        opensearch_client.create_index(test_index, index_config)

        # Test document upsert
        test_embedding = [0.1] * 1024
        doc_id = "test-doc-1"

        success = opensearch_client.upsert_vector(
            index_name=test_index,
            doc_id=doc_id,
            text_content="Test document content",
            embedding=test_embedding,
            metadata={"test": "metadata"},
            entity_type="candidate",
        )

        assert success, "Failed to upsert document"

        # Test vector search using the wait_for_searchable helper
        search_lambda = lambda: opensearch_client.search_similar_vectors(
            index_name=test_index,
            query_embedding=test_embedding,
            k=5,
            entity_type="candidate",
        )
        
        results = wait_for_searchable(search_func=search_lambda, expected_id=doc_id, max_wait_seconds=20)

        assert len(results) >= 1
        assert results[0]["id"] == doc_id
        assert results[0]["entity_type"] == "candidate"

        # Test document deletion
        deleted = opensearch_client.delete_document(test_index, results[0]["doc_id"]) # Usa el doc_id real del resultado
        assert deleted, "Failed to delete document"


class TestBedrockIntegration:
    """Integration tests specifically for Amazon Bedrock."""

    @pytest.fixture
    def bedrock_client(self):
        """Create real Bedrock client."""
        from embeddings.bedrock_embeddings import BedrockEmbeddingClient

        return BedrockEmbeddingClient(region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"))

    def test_single_embedding_generation(self, bedrock_client):
        """Test generating a single embedding with Bedrock."""
        test_text = "This is a test text for embedding generation."

        embedding = bedrock_client.embed_text(test_text)

        assert len(embedding) == 1024, "Embedding should have 1024 dimensions"
        assert all(isinstance(x, float) for x in embedding), "All embedding values should be floats"
        assert not all(
            x == embedding[0] for x in embedding
        ), "Embedding should not be all the same value"

    def test_batch_embedding_generation(self, bedrock_client):
        """Test generating multiple embeddings."""
        test_texts = [
            "Python developer with Django experience",
            "Full stack developer using React and Node.js",
            "DevOps engineer with AWS expertise",
        ]

        embeddings = bedrock_client.embed_batch(test_texts, batch_size=2)

        assert len(embeddings) == 3, "Should generate embeddings for all texts"

        # Check that embeddings are different (not all the same)
        for i, embedding in enumerate(embeddings):
            if embedding is not None:  # Skip failed embeddings
                assert len(embedding) == 1024, f"Embedding {i} should have 1024 dimensions"

                # Compare with other embeddings to ensure they're different
                for j, other_embedding in enumerate(embeddings):
                    if i != j and other_embedding is not None:
                        # Embeddings should be different (cosine similarity < 0.99)
                        similarity = sum(a * b for a, b in zip(embedding, other_embedding))
                        assert similarity < 0.99, f"Embeddings {i} and {j} are too similar"

    def test_embedding_consistency(self, bedrock_client):
        """Test that the same text produces consistent embeddings."""
        test_text = "Consistent embedding test text"

        # Generate embedding twice
        embedding1 = bedrock_client.embed_text(test_text)
        time.sleep(1)  # Small delay
        embedding2 = bedrock_client.embed_text(test_text)

        # Should be identical or very similar
        similarity = sum(a * b for a, b in zip(embedding1, embedding2))
        assert similarity > 0.99, "Same text should produce consistent embeddings"

    def test_text_length_handling(self, bedrock_client):
        """Test handling of different text lengths."""
        # Short text
        short_text = "Short."
        short_embedding = bedrock_client.embed_text(short_text)
        assert len(short_embedding) == 1024

        # Medium text
        medium_text = "This is a medium-length text " * 10
        medium_embedding = bedrock_client.embed_text(medium_text)
        assert len(medium_embedding) == 1024

        # Long text (will be truncated)
        long_text = "This is a very long text that should be truncated. " * 200
        long_embedding = bedrock_client.embed_text(long_text)
        assert len(long_embedding) == 1024

        # Embeddings should be different
        similarities = [
            sum(a * b for a, b in zip(short_embedding, medium_embedding)),
            sum(a * b for a, b in zip(short_embedding, long_embedding)),
            sum(a * b for a, b in zip(medium_embedding, long_embedding)),
        ]

        for sim in similarities:
            assert sim < 0.95, "Different texts should produce different embeddings"


class TestFullWorkflowIntegration:
    """Test complete workflows that might be used in production."""

    def test_candidate_onboarding_workflow(self):
        """Test the workflow for onboarding a new candidate."""
        if not os.getenv("OPENSEARCH_HOST"):
            pytest.skip("OPENSEARCH_HOST not configured")

        # Simulate a new candidate being added to the system
        new_candidate = {
            "id": f"new-candidate-{int(time.time())}",
            "name": "New Candidate",
            "title": "Software Engineer",
            "skills": ["Python", "PostgreSQL", "Docker"],
            "experience_years": 3,
            "location": "New York, NY",
            "summary": "Recent graduate with internship experience in backend development.",
            "created_at": "2025-07-11T10:00:00Z",
            "updated_at": "2025-07-11T10:00:00Z",
        }

        pipeline = EmbeddingsPipeline(
            opensearch_host=os.getenv("OPENSEARCH_HOST"),
            region=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        )

        # Setup indices
        pipeline.setup_indices()

        # Process the new candidate
        result = pipeline.process_entity("candidate", new_candidate)
        assert result["success"], f"Failed to onboard candidate: {result.get('error')}"

        # Verify candidate can be found in searches using the helper
        search_lambda = lambda: pipeline.search_similar(
            query_text="Python developer", entity_type="candidate", k=10, min_score=0.0
        )

        search_results = wait_for_searchable(
            search_func=search_lambda,
            expected_id=new_candidate["id"],
            max_wait_seconds=20
        )
        
        candidate_ids = [r["id"] for r in search_results]
        assert new_candidate["id"] in candidate_ids, "New candidate should be searchable"

    def test_job_matching_workflow(self):
        """Test the workflow for matching candidates to a new job posting."""
        if not os.getenv("OPENSEARCH_HOST"):
            pytest.skip("OPENSEARCH_HOST not configured")

        # Create pipeline
        pipeline = EmbeddingsPipeline(
            opensearch_host=os.getenv("OPENSEARCH_HOST"),
            region=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        )

        pipeline.setup_indices()

        # Add some test candidates first
        timestamp = int(time.time())
        test_candidates = []

        for i, base_candidate in enumerate(SAMPLE_CANDIDATES[:2]):
            candidate = base_candidate.copy()
            candidate["id"] = f"matching-test-candidate-{timestamp}-{i}"
            test_candidates.append(candidate)

        # Process candidates
        for candidate in test_candidates:
            result = pipeline.process_entity("candidate", candidate)
            assert result["success"], f"Failed to process candidate {candidate['id']}"

        # Create a new job posting
        new_job = {
            "id": f"matching-test-job-{timestamp}",
            "title": "Python Backend Developer",
            "company_name": "Test Company",
            "description": "We are looking for a Python developer with Django experience and AWS knowledge.",
            "skills_required": ["Python", "Django", "AWS", "PostgreSQL"],
            "experience_level": "mid",
            "location": "New York, NY",
            "remote_allowed": True,
            "status": "active",
            "created_at": "2025-07-11T10:00:00Z",
            "updated_at": "2025-07-11T10:00:00Z",
        }

        # Process the job posting
        job_result = pipeline.process_entity("job_posting", new_job)
        assert job_result["success"], f"Failed to process job: {job_result.get('error')}"

        # Wait for indexing
        time.sleep(3)

        # Find matching candidates for this job
        job_text = pipeline.text_builder.build_job_posting_text(new_job)
        matching_candidates = pipeline.search_similar(
            query_text=job_text, entity_type="candidate", k=5, min_score=0.1
        )

        # Should find at least some candidates
        print(f"Found {len(matching_candidates)} matching candidates for job {new_job['id']}")

        if matching_candidates:
            top_match = matching_candidates[0]
            print(f"Top match: {top_match['id']} with score {top_match['score']:.4f}")

            # Verify match quality
            assert top_match["score"] > 0.1, "Top match should have reasonable similarity score"
