# Tests for bedrock client.py
from embeddings.bedrock_embeddings import BedrockEmbeddingClient


def test_embed_text_stub():
    client = BedrockEmbeddingClient()
    vec = client.embed_text("hello world")
    assert len(vec) == 1024
    assert all(isinstance(x, float) for x in vec)
