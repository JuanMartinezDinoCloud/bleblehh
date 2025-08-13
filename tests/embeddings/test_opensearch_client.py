"""
Offline tests for OpenSearchVectorClient.

All network calls are stubbed so no AWS credentials or real cluster are required.
"""

import embeddings.opensearch_client as osc


class _StubOSBackend:
    """Minimal stub mimicking the OpenSearch low‑level client."""

    def index(self, *_, **__):
        # Return a fake response that looks like OpenSearch
        return {"_id": "doc‑123", "result": "created"}

    def search(self, *_, **__):
        # Return a deterministic k‑NN hit
        return {
            "hits": {
                "hits": [
                    {
                        "_id": "doc‑123",
                        "_score": 0.987,
                        "_source": {
                            "entity_id": "cand-001",
                            "entity_type": "candidate",
                            "text_content": "dummy",
                            "metadata": {},
                            "indexed_at": "2025‑01‑01T00:00:00Z",
                        },
                    }
                ]
            }
        }


def test_upsert_and_search(monkeypatch):
    # Instantiate the client with a dummy host (no real connection will be made)
    os_client = osc.OpenSearchVectorClient(host="dummy‑host")

    # Monkeypatch the internal .client with our stub
    monkeypatch.setattr(os_client, "client", _StubOSBackend())

    # Upsert should return True (created)
    ok = os_client.upsert_vector(
        index_name="idx",
        entity_id="cand‑001",
        text_content="dummy",
        embedding=[0.01] * 1024,
        metadata={},
        entity_type="candidate",
    )
    assert ok is True

    # Search should return the stubbed hit
    results = os_client.search_similar_vectors(index_name="idx", query_embedding=[0.02] * 1024, k=1)
    assert results and results[0]["entity_id"] == "cand-001"