import random
import pytest
from terms.models import CanonicalTerm

# --- Step 1: Import from the central data source ---
from tests.fixtures.sample_data import SAMPLE_CANDIDATES, SAMPLE_JOB_POSTINGS

def pytest_configure(config):
    """
    Disable pytest-cov when the run selects *only* the `integration` marker.
    """
    cov_plugin = config.pluginmanager.getplugin("cov")
    selected = (config.getoption("-m") or "").strip()
    if cov_plugin and selected == "integration":
        config.pluginmanager.unregister(cov_plugin)

# --- Step 2: Update fixtures to use the imported data ---
@pytest.fixture
def sample_candidate():
    """Fixture: Returns a copy of the first candidate from sample_data.py."""
    return SAMPLE_CANDIDATES[0].copy()

@pytest.fixture
def sample_job():
    """Fixture: Returns a copy of the first job from sample_data.py."""
    # We return a copy to ensure tests don't modify the original data source
    return SAMPLE_JOB_POSTINGS[0].copy()

@pytest.fixture(autouse=True)
def patch_bedrock(monkeypatch, request):
    if "integration" in (request.config.getoption("-m") or ""):
        return
    from embeddings import bedrock_embeddings
    if not hasattr(bedrock_embeddings.BedrockEmbeddingClient, "embed_text"):
        return

    def _fake_embed(self, text):
        import math
        random.seed(hash(text) & 0xFFFF)
        vec = [random.random() for _ in range(1024)]
        norm = math.sqrt(sum(x*x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec
    monkeypatch.setattr(bedrock_embeddings.BedrockEmbeddingClient, "embed_text", _fake_embed)

@pytest.fixture(autouse=True)
def patch_opensearch(monkeypatch, request):
    if "integration" in (request.config.getoption("-m") or ""):
        return
    from embeddings import opensearch_client
    import importlib

    class _FakeOS:
        def __init__(self, *a, **k): self.client = self
        def create_index(self, *a, **k): return True
        def upsert_vector(self, *a, **k): return True
        def search_similar_vectors(self, *a, **k):
            return [{"entity_id": "cand-001", "score": 0.99, "entity_type": "candidate", "text_content": "dummy", "metadata": {}, "indexed_at": "now"}]
        def get_index_stats(self, index_name, *args, **kwargs): return {"document_count": 0}
        def delete_index(self, index_name, *args, **kwargs): return True

    monkeypatch.setattr(opensearch_client, "OpenSearchVectorClient", _FakeOS)
    ep_module = importlib.import_module("embeddings.embeddings_pipeline")
    monkeypatch.setattr(ep_module, "OpenSearchVectorClient", _FakeOS, raising=False)

@pytest.fixture(autouse=True)
def patch_sanitizer(monkeypatch, request):
    if "integration" in (request.config.getoption("-m") or ""):
        return
    from terms import sanitizer_llm
    from embeddings import embeddings_pipeline as ep

    class _FakeSanitizer:
        def sanitize_terms(self, raw_terms):
            canonicals = []
            for rt in raw_terms:
                raw_val = rt.raw if hasattr(rt, "raw") else rt["raw"]
                type_val = rt.term_type if hasattr(rt, "term_type") else rt["term_type"]
                canonicals.append(CanonicalTerm(term_id=f"fake-{abs(hash(raw_val)) & 0xFFFF:x}", canonical=raw_val.title(), type=type_val, confidence=1.0))
            return canonicals

    monkeypatch.setattr(sanitizer_llm, "LLMSanitizer", lambda *a, **k: _FakeSanitizer())
    monkeypatch.setattr(ep, "LLMSanitizer", lambda *a, **k: _FakeSanitizer())