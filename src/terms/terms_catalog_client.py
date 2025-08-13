from __future__ import annotations

"""High-level client for the DynamoDB `terms_catalog` table.

Responsibilities:
- Serialize/deserialize `TermRecord` objects (Decimal/float, datetime ISO8601).
- Provide CRUD helpers (`put`, `get_by_id`, `batch_get`) and a typed query (`query_by_type`).
- Hide the low-level DynamoDB AttributeValue format behind Pydantic models.

Note: This client is intended for production use against AWS DynamoDB.
"""

import os
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Tuple, cast

import boto3
from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError

from .models import RawTermIn, TermRecord, TermType

_DESER = TypeDeserializer()


def _to_dynamodb_types(obj: Any) -> Any:
    """Recursively convert Python values to DynamoDB-friendly types.

    * Floats -> Decimal (required by DynamoDB)
    * Dicts/Lists -> walk structure and convert nested floats
    """
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, list):
        return [_to_dynamodb_types(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_dynamodb_types(v) for k, v in obj.items()}
    return obj


def _dump_record(record: TermRecord) -> Dict[str, Any]:
    """Serialize a `TermRecord` into a DynamoDB item dict.

    Converts datetimes to ISO strings and floats to Decimal so `put_item` accepts them.
    """
    data = record.model_dump()
    data["created_at"] = record.created_at.isoformat()
    data["updated_at"] = record.updated_at.isoformat()
    if data.get("indexed_at") and isinstance(data["indexed_at"], datetime):
        data["indexed_at"] = data["indexed_at"].isoformat()
    return cast(Dict[str, Any], _to_dynamodb_types(data))


def _load_record(item: Dict[str, Any]) -> TermRecord:
    """Deserialize a raw DynamoDB item dict back into a `TermRecord`.

    Expects the item to already be in plain Python types (not AttributeValue maps).
    """
    item = dict(item)
    if isinstance(item.get("created_at"), str):
        item["created_at"] = datetime.fromisoformat(item["created_at"])
    if isinstance(item.get("updated_at"), str):
        item["updated_at"] = datetime.fromisoformat(item["updated_at"])
    if "confidence" in item and isinstance(item["confidence"], Decimal):
        item["confidence"] = float(item["confidence"])
    return TermRecord(**item)


class TermsCatalogClient:
    """Thin wrapper around DynamoDB for storing and retrieving term metadata.

    Parameters
    ----------
    table_name : str | None
        DynamoDB table name (defaults to TERMS_TABLE_NAME env or 'terms_catalog').
    region : str | None
        AWS region (defaults to AWS_REGION/AWS_DEFAULT_REGION or 'us-east-1').
    """

    def __init__(self, table_name: str | None = None, *, region: str | None = None) -> None:
        self.table_name = table_name or os.getenv("TERMS_TABLE_NAME", "terms_catalog")
        self.region = region or os.getenv(
            "AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )

        self._resource = boto3.resource("dynamodb", region_name=self.region)
        self._table = self._resource.Table(self.table_name)
        self._client = boto3.client("dynamodb", region_name=self.region)

    def put(self, record: TermRecord) -> None:
        """Create or overwrite a term record in DynamoDB."""
        self._table.put_item(Item=_dump_record(record))

    def get_by_id(self, term_id: str) -> Optional[TermRecord]:
        """Return a `TermRecord` by primary key or `None` if it does not exist."""
        resp = self._table.get_item(Key={"term_id": term_id})
        item = resp.get("Item")
        return _load_record(item) if item else None

    def batch_get(self, term_ids: Iterable[str]) -> Dict[str, TermRecord]:
        """Fetch multiple records by `term_id`.

        Returns a dict mapping `term_id` -> `TermRecord`. Missing ids are omitted.
        """
        ids = list(term_ids)
        if not ids:
            return {}
        out: Dict[str, TermRecord] = {}
        for i in range(0, len(ids), 100):
            chunk = ids[i : i + 100]
            resp = self._client.batch_get_item(
                RequestItems={self.table_name: {"Keys": [{"term_id": {"S": tid}} for tid in chunk]}}
            )
            for item in resp.get("Responses", {}).get(self.table_name, []):
                python_item = {k: _DESER.deserialize(v) for k, v in item.items()}
                rec = _load_record(python_item)
                out[rec.term_id] = rec
        return out

    def query_by_type(
        self,
        term_type: TermType,
        *,
        limit: int = 50,
        last_evaluated_key: Optional[Dict[str, Any]] = None,
    ) -> Tuple[List[TermRecord], Optional[Dict[str, Any]]]:
        """Query the `type-index` GSI for all terms of a given `TermType`.

        Uses `Limit` parameter for page size. Returns (items, last_evaluated_key) so callers can paginate.
        """
        try:
            params: Dict[str, Any] = {
                "IndexName": "type-index",
                "KeyConditionExpression": Key("type").eq(term_type.value),
                "Limit": limit,
            }
            if last_evaluated_key:
                params["ExclusiveStartKey"] = last_evaluated_key
            resp = self._table.query(**params)
        except ClientError as e:
            if e.response["Error"].get("Code") == "ValidationException":
                raise RuntimeError("type-index GSI not found on terms_catalog") from e
            raise

        items = [_load_record(i) for i in resp.get("Items", [])]
        return items, resp.get("LastEvaluatedKey")

    def batch_lookup_by_raw_type(self, terms: list[RawTermIn]) -> dict[tuple[str, str], TermRecord]:
        """Group by type → query once per type → match in Python."""
        grouped: dict[str, set[str]] = {}
        for t in terms:
            grouped.setdefault(t.term_type.value, set()).add(t.raw.strip().lower())

        results: dict[tuple[str, str], TermRecord] = {}
        for type_value, raw_set in grouped.items():
            lek = None
            while True:
                items, lek = self.query_by_type(
                    TermType(type_value), limit=200, last_evaluated_key=lek
                )
                for rec in items:
                    canon_norm = rec.canonical.strip().lower()
                    if canon_norm in raw_set and (canon_norm, type_value) not in results:
                        results[(canon_norm, type_value)] = rec
                    for s in rec.synonyms:
                        s_norm = s.strip().lower()
                        if s_norm in raw_set and (s_norm, type_value) not in results:
                            results[(s_norm, type_value)] = rec
                if not lek:
                    break
        return results
