from embeddings.embeddings_pipeline import EmbeddingsPipeline


def test_process_entity(sample_candidate):
    """
    Happy-path test for a single candidate through the EmbeddingsPipeline.
    We set skip_embedding=True so no Bedrock credentials are needed.
    """
    pipeline = EmbeddingsPipeline(
        opensearch_host="dummy", region="us-east-1", index_name="test-index"
    )

    result = pipeline.process_entity(
        entity_type="candidate",
        entity_data=sample_candidate,
        skip_embedding=True,          # << avoid Bedrock call
    )

    assert result["success"] is True
    assert result["metrics"]["canonical_terms"] > 0