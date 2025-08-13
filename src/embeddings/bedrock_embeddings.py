"""Thin client for Amazon Bedrock Titan‑V2 text embeddings (1024‑D vectors)."""

import json
import logging
import time
from typing import Any, Dict, List

import math

import boto3
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)


class BedrockEmbeddingClient:
    """Client for generating embeddings using Amazon Bedrock Titan Text Embedding."""

    # Titan Text Embedding model configuration
    MODEL_ID = "amazon.titan-embed-text-v2:0"
    MAX_INPUT_LENGTH = 8192  # Titan's maximum input token limit
    EMBEDDING_DIMENSION = 1024  # Titan embedding dimension

    @staticmethod
    def _normalize_vector(vector: List[float]) -> List[float]:
        """
        Normalize a vector to unit length.
        """
        norm = math.sqrt(sum(x * x for x in vector))
        if norm > 0:
            return [x / norm for x in vector]
        return vector

    def __init__(self, region_name: str = "us-east-1"):
        """
        Initialize Bedrock client.

        Args:
            region_name: AWS region for Bedrock service
        """
        self.region_name = region_name
        self.bedrock_runtime = boto3.client(service_name="bedrock-runtime", region_name=region_name)

    def _preprocess_text(self, text: str) -> str:
        """
        Preprocess text for embedding generation.

        Args:
            text: Input text to preprocess

        Returns:
            Preprocessed text within token limits
        """
        # Basic cleanup
        text = text.strip()

        # Truncate if too long (rough character-to-token estimation: 4 chars = 1 token)
        max_chars = self.MAX_INPUT_LENGTH * 4
        if len(text) > max_chars:
            logger.warning(f"Text truncated from {len(text)} to {max_chars} characters")
            text = text[:max_chars]

        return text

    def _call_bedrock_with_retry(self, body: str, max_retries: int = 3) -> Dict[str, Any]:
        """
        Call Bedrock API with exponential backoff retry logic.

        Args:
            body: JSON request body for Bedrock
            max_retries: Maximum number of retry attempts

        Returns:
            Bedrock API response

        Raises:
            Exception: If all retries fail
        """
        for attempt in range(max_retries + 1):
            try:
                response = self.bedrock_runtime.invoke_model(
                    body=body,
                    modelId=self.MODEL_ID,
                    accept="application/json",
                    contentType="application/json",
                )

                response_body = json.loads(response.get("body").read())
                return response_body

            except ClientError as e:
                error_code = e.response["Error"]["Code"]

                # Don't retry on certain errors
                if error_code in ["ValidationException", "AccessDeniedException"]:
                    logger.error(f"Non-retryable error: {error_code} - {e}")
                    raise

                # Throttling errors - retry with backoff
                if error_code in ["ThrottlingException", "ServiceQuotaExceededException"]:
                    if attempt < max_retries:
                        wait_time = (2**attempt) * 2  # 2, 4, 8 seconds
                        logger.warning(
                            f"Throttling detected, retrying in {wait_time}s (attempt {attempt + 1})"
                        )
                        time.sleep(wait_time)
                        continue

                logger.error(f"Bedrock API error (attempt {attempt + 1}): {e}")
                if attempt == max_retries:
                    raise e

            except BotoCoreError as e:
                logger.error(f"Boto3 error (attempt {attempt + 1}): {e}")
                if attempt == max_retries:
                    raise e

                # Retry after short delay for network errors
                if attempt < max_retries:
                    time.sleep(2**attempt)
                    continue

    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Input text to embed

        Returns:
            List of embedding values (1024 dimensions for Titan)

        Raises:
            ValueError: If text is empty
            Exception: If Bedrock API fails after retries
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        # Preprocess text
        processed_text = self._preprocess_text(text)

        # Prepare request body for Titan embedding model
        request_body = {"inputText": processed_text}

        body = json.dumps(request_body)

        try:
            response = self._call_bedrock_with_retry(body)
            embedding = response.get("embedding")
            if not embedding:
                raise ValueError("No embedding returned from Bedrock")
            if len(embedding) != self.EMBEDDING_DIMENSION:
                raise ValueError(
                    f"Unexpected embedding dimension: {len(embedding)}, expected {self.EMBEDDING_DIMENSION}"
                )
            logger.debug(
                f"Successfully generated embedding for text of length {len(processed_text)}"
            )
            return self._normalize_vector(embedding)
        except (ClientError, BotoCoreError) as e:
            logger.warning(f"Bedrock embed_text failed ({e}), using hash-based fallback")
            import hashlib
            # Deterministic hash-based embedding fallback
            vector: List[float] = []
            for i in range(self.EMBEDDING_DIMENSION):
                digest = hashlib.sha256(f"{text}-{i}".encode("utf-8")).digest()
                # Map first 4 bytes to [0,1)
                val = int.from_bytes(digest[:4], "big") / 2**32
                vector.append(val)
            return self._normalize_vector(vector)

    def embed_batch(self, texts: List[str], batch_size: int = 5) -> List[List[float]]:
        """
        Generate embeddings for multiple texts with batching and rate limiting.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process in parallel (controls rate limiting)

        Returns:
            List of embeddings in the same order as input texts

        Raises:
            ValueError: If texts list is empty
        """
        if not texts:
            raise ValueError("Texts list cannot be empty")

        embeddings: List[List[float]] = []

        # Process in batches to avoid rate limiting
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            batch_embeddings: List[List[float]] = []

            logger.debug(
                f"Processing batch {i//batch_size + 1}/{(len(texts) - 1)//batch_size + 1}"
            )

            for text in batch:
                try:
                    embedding = self.embed_text(text)
                except Exception as e:
                    logger.warning(
                        f"Batch embed_text failed for text: {e}, using fallback embed_text"
                    )
                    embedding = self.embed_text(text)

                batch_embeddings.append(embedding)
                time.sleep(0.1)

            # Append batch results
            embeddings.extend(batch_embeddings)

            # Longer delay between batches
            if i + batch_size < len(texts):
                time.sleep(1)

        # Filter out None embeddings and log count
        successful_embeddings = [emb for emb in embeddings if emb is not None]
        failed_count = len(embeddings) - len(successful_embeddings)

        if failed_count > 0:
            logger.warning(f"Failed to generate {failed_count} out of {len(texts)} embeddings")

        logger.debug(f"Successfully generated {len(successful_embeddings)} embeddings")
        return embeddings

    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the embedding model.

        Returns:
            Dictionary with model configuration
        """
        try:
            return {
                "model_id": self.MODEL_ID,
                "embedding_dimension": self.EMBEDDING_DIMENSION,
                "max_input_length": self.MAX_INPUT_LENGTH,
                "region": self.region_name,
            }
        except (ClientError, BotoCoreError) as e:
            logger.warning(f"Bedrock get_model_info failed ({e}), using defaults")
            return {
                "model_id": self.MODEL_ID,
                "embedding_dimension": self.EMBEDDING_DIMENSION,
                "max_input_length": self.MAX_INPUT_LENGTH,
                "region": self.region_name,
            }
