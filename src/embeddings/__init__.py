"""
Embeddings module for BleBluBla GenAI pipeline.

This module provides components for converting Neptune entities into vector embeddings
and storing them in OpenSearch for semantic search and recommendation.

Main components:
- TextBuilder: Converts entity data to embedding-ready text
- BedrockEmbeddingClient: Generates embeddings using Amazon Bedrock Titan
- OpenSearchVectorClient: Manages vector storage and search in OpenSearch
- EmbeddingsPipeline: Orchestrates the complete pipeline

Example usage:
    from embeddings import EmbeddingsPipeline

    pipeline = EmbeddingsPipeline(
        opensearch_host="your-collection.us-east-1.aoss.amazonaws.com"
    )

    pipeline.setup_indices()

    result = pipeline.process_entity('candidate', candidate_data)
"""

from .bedrock_embeddings import BedrockEmbeddingClient
from .embeddings_pipeline import EmbeddingsPipeline
from .opensearch_client import OpenSearchVectorClient
from .text_builder import TextBuilder

__version__ = "0.1.0"
__author__ = "DinoCloud"

__all__ = ["TextBuilder", "BedrockEmbeddingClient", "OpenSearchVectorClient", "EmbeddingsPipeline"]
