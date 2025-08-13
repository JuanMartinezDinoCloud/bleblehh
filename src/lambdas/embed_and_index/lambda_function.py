"""
Lambda: embed_and_index
-----------------------

Processes Neptune Stream (or SQS-wrapped) events, normalizes each entity,
generates a Bedrock-Titan embedding, and upserts/deletes the document in
Amazon OpenSearch Serverless.

Environment variables
---------------------
OPENSEARCH_HOST  – OpenSearch Serverless collection endpoint
INDEX_NAME       – Destination index name
AWS_REGION       – AWS region (default: us-east-1)
LOG_LEVEL        – Python logging level (default: INFO)
"""

import json
import logging
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import boto3

# Setup logging
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
logger = logging.getLogger()
logger.setLevel(getattr(logging, LOG_LEVEL))
logger.info(
    "CallerIdentity inside lambda: %s", json.dumps(boto3.client("sts").get_caller_identity())
)


def _load_config() -> Dict[str, str]:
    """Load required configuration from environment each invocation."""
    return {
        "OPENSEARCH_HOST": os.getenv("OPENSEARCH_HOST", ""),
        "INDEX_NAME": os.getenv("INDEX_NAME", ""),
        "AWS_REGION": os.getenv("AWS_REGION", "us-east-1"),
    }


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    AWS Lambda handler to process Neptune events and generate embeddings.

    Supported event formats:
    1. Direct Neptune Streams event
    2. SQS message containing Neptune event
    3. Manual testing event

    Args:
        event: Lambda event (Neptune stream, SQS, or test)
        context: Lambda context

    Returns:
        Dict with processing results

    Raises:
        ValueError: If required environment variables are not set
    """
    start_time = time.time()
    cfg = _load_config()

    try:
        logger.info("Processing event: %s", json.dumps(event, default=str))

        # Validate configuration (load fresh each call)
        if not cfg["OPENSEARCH_HOST"] or not cfg["INDEX_NAME"]:
            raise ValueError("OPENSEARCH_HOST and INDEX_NAME environment variables must be set")

        # Extract records first; skip heavy init if nothing to do
        records = extract_records_from_event(event)
        if not records:
            logger.warning("No records found in event")
            return create_response(200, "No records to process", [])

        # Initialize components (lazy loading for performance)
        embeddings_pipeline = get_embeddings_pipeline(
            opensearch_host=cfg["OPENSEARCH_HOST"],
            index_name=cfg["INDEX_NAME"],
            region=cfg["AWS_REGION"],
        )
        neptune_transformer = get_neptune_transformer()

        logger.info("Processing %d records", len(records))

        # Process each record
        results = []
        successful_count = 0

        for i, record in enumerate(records):
            try:
                logger.info("Processing record %d/%d", i + 1, len(records))

                # Process individual record
                result = process_single_record(
                    record=record, transformer=neptune_transformer, pipeline=embeddings_pipeline
                )

                results.append(result)

                if result["success"]:
                    successful_count += 1
                    logger.info("Record %d processed successfully: %s", i + 1, result["entity_id"])
                else:
                    logger.error("Record %d failed: %s", i + 1, result["error"])

            except Exception as e:
                error_result = {
                    "record_index": i,
                    "success": False,
                    "error": str(e),
                    "entity_id": None,
                    "entity_type": None,
                }
                results.append(error_result)
                logger.error("Failed to process record %d: %s", i + 1, e)

        # Calculate metrics
        duration = time.time() - start_time

        logger.info(
            "Batch processing completed: %d/%d successful in %.2fs",
            successful_count,
            len(records),
            duration,
        )

        # Emit CloudWatch metrics
        emit_metrics(
            total_records=len(records), successful_records=successful_count, duration=duration
        )

        # Determine status code
        if successful_count == len(records):
            status_code = 200
            message = "All records processed successfully"
        elif successful_count > 0:
            status_code = 207  # Multi-status
            message = f"Partial success: {successful_count}/{len(records)} records processed"
        else:
            status_code = 500
            message = "All records failed to process"

        return create_response(
            status_code,
            message,
            results,
            {
                "total_records": len(records),
                "successful_records": successful_count,
                "failed_records": len(records) - successful_count,
                "duration_seconds": duration,
            },
        )

    except Exception as e:
        logger.error("Lambda execution failed: %s", e)
        import traceback

        logger.error(traceback.format_exc())

        return create_response(500, f"Lambda execution failed: {str(e)}", [])


def extract_records_from_event(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extracts records from the event based on its format.

    Supported formats:
    1. SQS event: event['Records'] with body containing Neptune event
    2. Direct Neptune Streams event
    3. Test event with 'test_records' array
    4. Single event for testing with 'eventId' and 'data'

    Returns:
        List of Neptune event records
    """
    records = []

    # Format 1: SQS event
    if "Records" in event:
        for sqs_record in event["Records"]:
            if "body" in sqs_record:
                try:
                    # Parse SQS message body
                    body = json.loads(sqs_record["body"])

                    # Body may contain Neptune event directly
                    if "eventSource" in body and body.get("eventSource") == "neptune.amazonaws.com":
                        records.append(body)
                    # Or it may be a wrapper with the event
                    elif "neptune_event" in body:
                        records.append(body["neptune_event"])

                except json.JSONDecodeError as e:
                    logger.error("Failed to parse SQS record body: %s", e)
                    continue

    # Format 2: Direct Neptune Streams event
    elif "eventSource" in event and event.get("eventSource") == "neptune.amazonaws.com":
        records.append(event)

    # Format 3: Test event
    elif "test_records" in event:
        records = event["test_records"]

    # Format 4: Single event for testing
    elif "eventId" in event and "data" in event:
        records.append(event)

    # Format 5: Direct candidate/job dict used by offline tests
    elif "id" in event and "raw_terms" in event:
        # Treat as a pre‑flattened entity (candidate or job)
        return [event]

    return records


def process_single_record(
    record: Dict[str, Any], transformer: Any, pipeline: Any
) -> Dict[str, Any]:
    """
    Processes a single Neptune record.

    Args:
        record: Neptune stream event
        transformer: NeptuneDataTransformer instance
        pipeline: EmbeddingsPipeline instance

    Behavior:
        - For REMOVE events, deletes the entity from the index.
        - For INSERT or MODIFY events, transforms and upserts the entity.
        - Supports 'Candidate' and 'JobPosting' entity types.

    Returns:
        Dict with processing result including success status, entity info, operation type, and error if any.
    """
    # ------------------------------------------------------------------
    # Short‑circuit for offline tests: record is already a flat entity
    # ------------------------------------------------------------------
    if "raw_terms" in record:
        entity_type = (
            "candidate"
            if "skills" in record or "experience_years" in record
            else "job_posting"
        )
        result_dict = pipeline.process_entity(entity_type=entity_type, entity_data=record)
        success = result_dict.get("success", False)

        return {
            "success": success,
            "entity_id": record.get("id"),
            "entity_type": entity_type,
            "operation": "upsert",
            "error": None if success else result_dict.get("error", "Pipeline processing failed"),
        }

    try:
        # Validate record structure
        if "data" not in record:
            raise ValueError("Record missing 'data' field")

        data = record["data"]
        event_name = record.get("eventName", "UNKNOWN")

        # Extract entity info
        entity_id = data.get("id")
        entity_label = data.get("label")
        entity_properties = data.get("properties", {})

        if not entity_id:
            raise ValueError("Entity ID not found in record")

        if not entity_label:
            raise ValueError("Entity label not found in record")

        logger.info("Processing %s %s - %s", entity_label, entity_id, event_name)

        # Handle DELETE events
        if event_name == "REMOVE":
            success = pipeline.delete_entity(entity_id)
            return {
                "success": success,
                "entity_id": entity_id,
                "entity_type": entity_label.lower(),
                "operation": "delete",
                "error": None if success else "Delete operation failed",
            }

        # Handle INSERT/MODIFY events
        if event_name in ["INSERT", "MODIFY"]:
            # Transform data based on entity type
            if entity_label == "Candidate":
                transformed_data = transformer.transform_candidate(entity_properties)
                entity_type = "candidate"
            elif entity_label == "JobPosting":
                transformed_data = transformer.transform_job_posting(entity_properties)
                entity_type = "job_posting"
            else:
                raise ValueError(f"Unsupported entity type: {entity_label}")

            # Add entity ID
            transformed_data["id"] = entity_id

            # Process through pipeline
            success = pipeline.process_entity(entity_data=transformed_data, entity_type=entity_type)

            return {
                "success": success,
                "entity_id": entity_id,
                "entity_type": entity_type,
                "operation": "upsert",
                "transformed_data": transformed_data if success else None,
                "error": None if success else "Pipeline processing failed",
            }

        else:
            raise ValueError(f"Unsupported event type: {event_name}")

    except Exception as e:
        logger.error("Error processing record: %s", e)
        return {
            "success": False,
            "entity_id": record.get("data", {}).get("id"),
            "entity_type": record.get("data", {}).get("label", "").lower(),
            "operation": "error",
            "error": str(e),
        }


def get_embeddings_pipeline(opensearch_host: str, index_name: str, region: str):
    """
    Initialize (or return cached) EmbeddingsPipeline.
    Cache is invalidated if host or index changes between invocations.
    """
    cache_key = (opensearch_host, index_name, region)
    if (
        not hasattr(get_embeddings_pipeline, "_cache")
        or getattr(get_embeddings_pipeline, "_cache_key", None) != cache_key
    ):
        try:
            import os
            import sys

            lambda_path = "/opt/python"
            if os.path.exists(lambda_path):
                sys.path.insert(0, lambda_path)
            local_src = os.path.join(os.path.dirname(__file__), "..", "..", "..")
            if os.path.exists(local_src):
                sys.path.insert(0, local_src)
            from embeddings.embeddings_pipeline import EmbeddingsPipeline

            pipeline = EmbeddingsPipeline(
                opensearch_host=opensearch_host,
                index_name=index_name,
                region=region,
            )
            get_embeddings_pipeline._cache = pipeline
            get_embeddings_pipeline._cache_key = cache_key
            logger.info(
                "EmbeddingsPipeline initialized successfully (host=%s index=%s)",
                opensearch_host,
                index_name,
            )
        except Exception as e:
            logger.error("Failed to initialize EmbeddingsPipeline: %s", e)
            raise
    return get_embeddings_pipeline._cache


def get_neptune_transformer():
    """
    Initializes NeptuneDataTransformer with lazy loading.
    Caches the transformer instance.
    """
    if not hasattr(get_neptune_transformer, "_transformer"):
        try:
            from embeddings.neptune_integration import BleBluBlaNeptuneTransformer

            transformer = BleBluBlaNeptuneTransformer()
            get_neptune_transformer._transformer = transformer
            logger.info("NeptuneDataTransformer initialized successfully")

        except Exception as e:
            logger.error("Failed to initialize NeptuneDataTransformer: %s", e)
            raise

    return get_neptune_transformer._transformer


def emit_metrics(total_records: int, successful_records: int, duration: float):
    """
    Emit custom CloudWatch metrics.

    Duration is provided in seconds; metric is emitted in milliseconds.
    """
    try:
        import boto3

        region = os.getenv("AWS_REGION", "us-east-1")
        cloudwatch = boto3.client("cloudwatch", region_name=region)

        # Emit metrics
        cloudwatch.put_metric_data(
            Namespace="BleBluBla/Embeddings",
            MetricData=[
                {
                    "MetricName": "ProcessedRecords",
                    "Value": successful_records,
                    "Unit": "Count",
                    "Dimensions": [{"Name": "FunctionName", "Value": "embed_and_index"}],
                },
                {
                    "MetricName": "FailedRecords",
                    "Value": total_records - successful_records,
                    "Unit": "Count",
                    "Dimensions": [{"Name": "FunctionName", "Value": "embed_and_index"}],
                },
                {
                    "MetricName": "ProcessingDuration",
                    "Value": duration * 1000,  # Convert to milliseconds
                    "Unit": "Milliseconds",
                    "Dimensions": [{"Name": "FunctionName", "Value": "embed_and_index"}],
                },
                {
                    "MetricName": "SuccessRate",
                    "Value": (successful_records / total_records * 100) if total_records > 0 else 0,
                    "Unit": "Percent",
                    "Dimensions": [{"Name": "FunctionName", "Value": "embed_and_index"}],
                },
            ],
        )

        logger.info(
            "Metrics emitted: %d/%d records in %.2fs",
            successful_records,
            total_records,
            duration,
        )

    except Exception as e:
        logger.warning("Failed to emit CloudWatch metrics: %s", e)


def create_response(
    status_code: int,
    message: str,
    results: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Creates a standard lambda response.
    """
    response = {
        "statusCode": status_code,
        "message": message,
        "results": results,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }

    if metadata:
        response["metadata"] = metadata

    return response
