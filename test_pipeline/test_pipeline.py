import json
import pytest
import sys
from pathlib import Path

# --- Step 1: Fix Python's import path ---
# This adds the project's root directory ("bleblubla-gen-ai/") to the path,
# allowing us to import from the 'tests' module.
PROJ_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJ_ROOT))

# --- Step 2: Import from the central data source ---
from tests.fixtures.sample_data import SAMPLE_CANDIDATES

# --- Step 3: Define Mocking Functions ---

def patch_opensearch(monkeypatch):
    """Stub the real OpenSearch client."""
    from embeddings import opensearch_client, embeddings_pipeline
    class _FakeOS:
        def __init__(self, *a, **k): self.client = self
        def create_index(self, *a, **k): return True
        def upsert_vector(self, *a, **k):
            print("--> (Mocked) Upserting vector to OpenSearch...")
            return True
        def health_check(self, *a, **k): return True
    monkeypatch.setattr(opensearch_client, "OpenSearchVectorClient", _FakeOS)
    monkeypatch.setattr(embeddings_pipeline, "OpenSearchVectorClient", _FakeOS)

def patch_bedrock_embeddings(monkeypatch):
    """Stub the Bedrock client for EMBEDDINGS."""
    from embeddings import bedrock_embeddings
    def _fake_embed(self, text): return [0.123] * 1024
    monkeypatch.setattr(bedrock_embeddings.BedrockEmbeddingClient, "embed_text", _fake_embed)

def patch_sanitizer_llm(monkeypatch):
    """Stub the Bedrock LLM client used by the SANITIZER."""
    from llm import bedrock_client
    def fake_sanitize(self, raw: str, term_type: str, industries: list = None):
        return {
            "canonical": raw.title(), "validated_type": term_type, "confidence": 0.99,
            "synonyms": [raw.lower()], "industries": industries or []
        }
    monkeypatch.setattr(bedrock_client.BedrockLLMClient, 'sanitize', fake_sanitize)

# --- Step 4: Main Execution Logic ---

def run_pipeline():
    """Initializes and runs the pipeline with mocked dependencies."""
    from embeddings.embeddings_pipeline import EmbeddingsPipeline
    
    pipeline = EmbeddingsPipeline(
        opensearch_host="dummy-host-will-be-mocked",
        region="us-east-1",
        index_name="test-index"
    )

    candidate_data = SAMPLE_CANDIDATES[0].copy()

    print("--- Input Candidate Data (from sample_data.py) ---")
    print(json.dumps(candidate_data, indent=2))

    result = pipeline.process_entity(
        entity_type="candidate", entity_data=candidate_data, skip_embedding=False
    )

    if result["success"]:
        canonical_terms = candidate_data.get("canonical_terms", [])
        
        document_to_upsert = {
            "entity_id": result["entity_id"], "entity_type": result["entity_type"],
            "text_content": pipeline.text_builder.build_text("candidate", candidate_data, canonical_terms),
            "embedding": "<omitted>",
            "metadata": pipeline.text_builder.extract_metadata("candidate", candidate_data),
            "indexed_at": "now", "schema_version": "1.1.1",
        }
        document_to_upsert["metadata"]["canonical_terms"] = [pipeline._canon_to_dict(ct) for ct in canonical_terms]
        document_to_upsert["metadata"]["canonical_term_ids"] = [ct.term_id for ct in canonical_terms]

        print("\n--- CanonicalTerm results (including all harvested terms) ---")
        for ct in canonical_terms:
            print(f"  canonical='{ct.canonical}', term_id={ct.term_id}, type={ct.type.value}, confidence={ct.confidence:.2f}")

        print("\n--- Built embedding text ---")
        print(document_to_upsert["text_content"])

        print("\n--- Document to upsert ---")
        print(json.dumps(document_to_upsert, indent=2, default=str))
    else:
        print("\n--- Pipeline Processing Failed ---")
        print(result.get("error"))

# --- Step 5: Runner for Standalone Execution ---
if __name__ == "__main__":
    mp = pytest.MonkeyPatch()
    patch_opensearch(mp)
    patch_bedrock_embeddings(mp)
    patch_sanitizer_llm(mp)
    run_pipeline()
    mp.undo()