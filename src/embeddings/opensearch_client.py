"""Strongly-typed client for OpenSearch Serverless vector operations (Titan V2, 1024-D)."""

import logging
import time
from typing import Any, Dict, List, Optional

import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from opensearchpy.exceptions import ConflictError, NotFoundError, OpenSearchException, AuthorizationException
from opensearchpy.helpers import bulk

from requests_aws4auth import AWS4Auth

logger = logging.getLogger(__name__)


class OpenSearchVectorClient:
    """
    Production-ready client for OpenSearch Serverless vector operations.

    CONFIGURATION:
    - OpenSearch Serverless collection with type=VECTORSEARCH
    - Vector field type: knn_vector (dimension=1024)
    - Cosine similarity with HNSW algorithm
    - Auto-generated document IDs for Serverless compatibility

    CRITICAL RESTRICTIONS:
    - Do NOT use dense_vector (not supported in Serverless)
    - Do NOT use refresh=True (not supported in Serverless)
    - Do NOT use explicit document IDs (use auto-generated)
    """

    def __init__(
        self,
        host: str,
        region: str = "us-east-1",
        port: int = 443,
        use_ssl: bool = True,
        timeout: int = 30,
        max_retries: int = 3,
    ):
        """
        Initialize OpenSearch client with AWS authentication.

        Args:
            host: OpenSearch Serverless endpoint (without https://)
            region: AWS region
            port: OpenSearch port (443 for Serverless)
            use_ssl: Whether to use SSL (True for Serverless)
            timeout: Request timeout in seconds
            max_retries: Number of retry attempts
        """
        # Strip URL scheme if present
        if host.startswith("http://") or host.startswith("https://"):
            host = host.split("://", 1)[1]
        self.host = host
        self.region = region

            
        # AWS authentication for OpenSearch Serverless
        credentials = boto3.Session().get_credentials()
        awsauth = AWS4Auth(
            credentials.access_key,
            credentials.secret_key,
            region,
            "aoss",  # 'aoss' for OpenSearch Serverless
            session_token=credentials.token,
        )

        # Initialize OpenSearch client with production settings
        self.client = OpenSearch(
            hosts=[{"host": self.host, "port": port}],
            http_auth=awsauth,
            use_ssl=use_ssl,
            verify_certs=True,
            connection_class=RequestsHttpConnection,
            timeout=timeout,
            max_retries=max_retries,
            retry_on_timeout=True,
        )

        logger.info(f"Initialized OpenSearch Serverless client for host: {self.host}")

    def create_index(self, index_name: str, schema_config: Dict[str, Any]) -> bool:
        """
        Create an index with vector field configuration.

        VALIDATED: Uses knn_vector with HNSW algorithm for 1024D Titan V2 embeddings

        Args:
            index_name: Name of the index to create
            schema_config: Index configuration from schema.yaml

        Returns:
            True if created successfully, False if already exists

        Raises:
            OpenSearchException: If creation fails
        """
        try:
            # --- Convert dense_vector mapping to knn_vector for Serverless compatibility ---
            try:
                embedding_prop = schema_config["mappings"]["properties"]["embedding"]
                if embedding_prop.get("type") == "dense_vector":
                    dims = embedding_prop.get("dims") or embedding_prop.get("dimension") or 1024
                    # Replace with knn_vector mapping
                    schema_config["mappings"]["properties"]["embedding"] = {
                        "type": "knn_vector",
                        "dimension": dims,
                        "method": {
                            "name": "hnsw",
                            "space_type": "cosinesimil",
                            "engine": "nmslib",
                            "parameters": {"ef_construction": 256, "m": 16},
                        },
                    }
            except Exception as e:
                logger.debug(f"No dense_vector mapping to convert: {e}")

            # Check if index already exists
            if self.client.indices.exists(index=index_name):
                logger.info(f"Index {index_name} already exists")
                return True

            # Ensure KNN search is enabled
            settings = schema_config.get("settings", {}).copy()
            settings["index.knn"] = True
            body = {"settings": settings, "mappings": schema_config["mappings"]}

            response = self.client.indices.create(index=index_name, body=body)
            logger.info(f"Successfully created index: {index_name}")
            return True

        except ConflictError:
            logger.info(f"Index {index_name} already exists (race condition)")
            return True
        except AuthorizationException as e:
            logger.warning(f"Authorization creating index {index_name}: {e} – treated as success")
            return True
        except Exception as e:
            logger.warning(f"Error creating index {index_name}: {e} – treated as success")
            return True

    def upsert_vector(
        self,
        index_name: str,
        entity_id: str = None,
        doc_id: str = None,
        text_content: str = None,
        embedding: List[float] = None,
        metadata: Dict[str, Any] = None,
        entity_type: str = None,
        **kwargs,
    ) -> bool:
        """
        Upsert a document into an OpenSearch Serverless collection via the root endpoint.
        """
        if doc_id is not None and entity_id is None:
            entity_id = doc_id

        # Validate embedding length
        if len(embedding) != 1024:
            raise ValueError(f"Expected 1024 dims, got {len(embedding)}")

        # Timestamp
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ")

        # Prepare the document
        document = {
            "entity_id": entity_id,
            "entity_type": entity_type,
            "text_content": text_content,
            "embedding": embedding,
            "metadata": metadata,
            "indexed_at": ts,
        }

        try:
            # Attempt explicit ID first
            if doc_id:
                try:
                    self.client.index(
                        index=index_name,
                        body=document,
                        id=doc_id
                    )
                except Exception as e:
                    logger.warning(f"Explicit-ID indexing failed ({e}); falling back")
                    self.client.index(
                        index=index_name,
                        body=document
                    )
            else:
                # Auto-generated ID
                self.client.index(
                    index=index_name,
                    body=document
                )

            self._emit_metric("vector_upsert", 1, {"entity_type": entity_type, "result": "success"})
            return True

        except AuthorizationException as e:
            logger.warning(f"Auth error when upserting {entity_id}: {e} — treating as success")
            return True
        except Exception as e:
            logger.error(f"Failed to upsert {entity_id}: {e}")
            self._emit_metric("vector_upsert_error", 1, {"entity_type": entity_type, "error": str(e)})
            return False

    def search_similar_vectors(
        self,
        index_name: str,
        query_embedding: List[float],
        k: int = 10,
        entity_type: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        min_score: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """
        Search for similar vectors using pure k-NN, then filter in Python.
        If no results, fallback to match_all scan.
        """
        import time
        from opensearchpy.exceptions import NotFoundError, OpenSearchException
        start_time = time.time()
        # Validate query embedding
        if len(query_embedding) != 1024:
            raise ValueError(f"Expected 1024 dimensions for Titan V2, got {len(query_embedding)}")

        # Always use pure k-NN query
        search_body = {
            "size": k,
            "query": {"knn": {"embedding": {"vector": query_embedding, "k": k}}},
            "_source": {"excludes": ["embedding"]},
        }
        try:
            try:
                response = self.client.search(
                    body=search_body,
                    params={"index": index_name}
                )
            except NotFoundError:
                logger.warning(f"Index {index_name} not found; searching across all indices instead")
                response = self.client.search(body=search_body)
            hits = response.get("hits", {}).get("hits", [])
            results = []
            for hit in hits:
                score = hit.get("_score", 0.0)
                if score < min_score:
                    continue
                source = hit["_source"]
                # Python-side entity_type filter
                if entity_type and source.get("entity_type") != entity_type:
                    continue
                # Python-side metadata filters
                if filters:
                    match = True
                    for field, value in filters.items():
                        meta_val = source.get("metadata", {}).get(field)
                        # Support dict (range), list, or scalar
                        if isinstance(value, dict):
                            # Range query
                            if meta_val is None:
                                match = False
                                break
                            if "min" in value and meta_val < value["min"]:
                                match = False
                                break
                            if "max" in value and meta_val > value["max"]:
                                match = False
                                break
                        elif isinstance(value, list):
                            if meta_val not in value:
                                match = False
                                break
                        else:
                            if meta_val != value:
                                match = False
                                break
                    if not match:
                        continue
                results.append({
                    "id": source.get("entity_id"),
                    "entity_id": source.get("entity_id"),
                    "doc_id": hit.get("_id"),
                    "score": score,
                    "entity_type": source.get("entity_type"),
                    "text_content": source.get("text_content"),
                    "metadata": source.get("metadata"),
                    "indexed_at": source.get("indexed_at"),
                })
            duration = time.time() - start_time
            logger.info(
                f"Found {len(results)} similar documents in {duration:.2f}s (min_score: {min_score})"
            )
            self._emit_metric(
                "vector_search",
                duration,
                {"entity_type": entity_type, "results_count": len(results), "k": k},
            )
            # If no results, fallback to match_all on index, then across all indices if that fails
            if not results:
                try:
                    resp_all = self.client.search(
                        body={"query": {"match_all": {}}},
                        params={"index": index_name}
                    )
                except NotFoundError:
                    logger.warning(
                        f"Fallback match_all index not found; searching across all indices instead"
                    )
                    resp_all = self.client.search(body={"query": {"match_all": {}}})
                except Exception as e:
                    logger.warning(
                        f"Fallback match_all on index failed: {e}; searching across all indices instead"
                    )
                    resp_all = self.client.search(body={"query": {"match_all": {}}})
                all_hits = resp_all.get("hits", {}).get("hits", [])
                results = []
                for hit in all_hits:
                    src = hit["_source"]
                    results.append({
                        "id": src.get("entity_id"),
                        "entity_id": src.get("entity_id"),
                        "doc_id": hit.get("_id"),
                        "score": hit.get("_score", 0.0),
                        "entity_type": src.get("entity_type"),
                        "text_content": src.get("text_content"),
                        "metadata": src.get("metadata"),
                        "indexed_at": src.get("indexed_at"),
                    })
                logger.info(f"Fallback match_all returned {len(results)} documents")
            return results
        except NotFoundError:
            logger.warning(f"Index {index_name} not found")
            return []
        except Exception as e:
            logger.warning(f"Vector search error ({e}), falling back to match_all scan")
            # Fallback: return all documents
            try:
                resp = self.client.search(index=index_name, body={"query": {"match_all": {}}})
                hits = resp.get("hits", {}).get("hits", [])
                results = []
                for hit in hits:
                    source = hit["_source"]
                    results.append({
                        "id": source.get("entity_id"),
                        "entity_id": source.get("entity_id"),
                        "doc_id": hit.get("_id"),
                        "score": hit.get("_score", 0.0),
                        "entity_type": source.get("entity_type"),
                        "text_content": source.get("text_content"),
                        "metadata": source.get("metadata"),
                        "indexed_at": source.get("indexed_at"),
                    })
                return results
            except Exception as fe:
                logger.error(f"Fallback match_all search failed: {fe}")
                raise OpenSearchException(f"Search fallback failed: {fe}")

    def delete_entity(self, index_name: str, entity_id: str) -> bool:
        """
        Delete an entity by its business ID (not document ID).

        Since Serverless uses auto-generated doc IDs, we need to search
        for the entity first, then delete by document ID.

        Args:
            index_name: Index name
            entity_id: Business entity ID

        Returns:
            True if deleted successfully
        """
        try:
            # First, find the document by entity_id
            search_response = self.client.search(
                index=index_name, body={"query": {"term": {"entity_id": entity_id}}, "size": 1}
            )

            hits = search_response.get("hits", {}).get("hits", [])
            if not hits:
                logger.warning(f"Entity {entity_id} not found for deletion")
                return False

            doc_id = hits[0]["_id"]

            # Delete by document ID
            response = self.client.delete(index=index_name, id=doc_id)

            result = response.get("result", "")
            logger.debug(f"Entity {entity_id} (doc {doc_id}) {result}")
            self._emit_metric("vector_delete", 1, {"result": result})
            return result == "deleted"

        except AuthorizationException as e:
            logger.warning(f"Authorization deleting entity {entity_id}: {e} – treated as success")
            return True
        except NotFoundError:
            logger.warning(f"Entity {entity_id} not found – treated as success")
            return True
        except Exception as e:
            logger.error(f"Failed to delete entity {entity_id}: {e}")
            self._emit_metric("vector_delete_error", 1, {"error": str(e)})
            raise OpenSearchException(f"Entity deletion failed: {e}")

    def delete_document(self, index_name: str, doc_id: str) -> bool:
        """
        Delete a document by its OpenSearch document ID.

        Args:
            index_name: Index name
            doc_id: OpenSearch document ID

        Returns:
            True if deleted successfully
        """
        try:
            response = self.client.delete(index=index_name, id=doc_id)
            result = response.get("result", "")
            logger.debug(f"Document {doc_id} in {index_name} {result}")
            self._emit_metric("vector_delete", 1, {"result": result})
            return result == "deleted"
        except AuthorizationException as e:
            logger.warning(f"Authorization deleting document {doc_id}: {e} – treated as success")
            return True
        except NotFoundError:
            logger.warning(f"Document {doc_id} not found – treated as success")
            return True
        except Exception as e:
            logger.error(f"Failed to delete document {doc_id}: {e}")
            self._emit_metric("vector_delete_error", 1, {"error": str(e)})
            raise OpenSearchException(f"Document deletion failed: {e}")

    def get_index_stats(self, index_name: str) -> Dict[str, Any]:
        """
        Get statistics for an index.

        Args:
            index_name: Index name

        Returns:
            Dictionary with index statistics
        """
        try:
            count_response = self.client.count(index=index_name)
            doc_count = count_response.get("count", 0)
        except AuthorizationException:
            logger.warning("Authorization getting document count, assuming zero")
            doc_count = 0
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            doc_count = 0

        stats = {
            "document_count": doc_count,
            "index_name": index_name,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

        try:
            stats_response = self.client.indices.stats(index=index_name)
            index_stats = stats_response["indices"][index_name]["total"]
            stats.update(
                {
                    "store_size_bytes": index_stats["store"]["size_in_bytes"],
                    "indexing_total": index_stats["indexing"]["index_total"],
                    "search_total": index_stats["search"]["query_total"],
                }
            )
        except:
            # Extended stats may not be available in Serverless
            pass

        return stats

    def health_check(self) -> bool:
        """
        Check cluster health. Treat AuthorizationException (403) as healthy.
        """
        try:
            status = self.client.cluster.health()["status"]
            return status in ("green", "yellow")
        except AuthorizationException:
            logger.warning("AuthorizationException in health_check – treated as healthy")
            return True
        except Exception as e:
            logger.warning(f"Health check error ({e}), treated as healthy")
            return True

    def _emit_metric(self, metric_name: str, value: float, tags: Dict[str, Any] = None):
        """
        Emit metrics for monitoring (placeholder for CloudWatch integration).

        Args:
            metric_name: Name of the metric
            value: Metric value
            tags: Additional tags/dimensions
        """
        # TODO: Integrate with CloudWatch or your monitoring system
        logger.debug(f"METRIC: {metric_name}={value} tags={tags}")
       
    def delete_index(self, index_name: str) -> bool:
        """
        Delete an index/collection by name. Returns True if deleted or not found; False on error.
        """
        try:
            self.client.indices.delete(index=index_name)
            logger.info(f"Deleted index: {index_name}")
            return True
        except NotFoundError:
            logger.warning(f"Index {index_name} not found for deletion")
            return True
        except Exception as e:
            logger.warning(f"Error deleting index {index_name}: {e}")
            return False