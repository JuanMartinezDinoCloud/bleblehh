from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import boto3
from botocore.exceptions import ClientError

log = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parents[1] / "prompts" / "prompts.txt"


def _load_prompt() -> str:
    try:
        return _PROMPT_PATH.read_text(encoding="utf-8")
    except FileNotFoundError as e:
        log.error(f"[Prompt Load Error] Prompt file not found at {_PROMPT_PATH}: {e}")
        raise RuntimeError(f"Prompt file missing: {_PROMPT_PATH}") from e


def _extract_text(resp: Dict[str, Any]) -> str:
    try:
        for block in resp["output"]["message"]["content"]:
            if block.get("text"):
                return block["text"]
        return ""
    except Exception:
        return json.dumps(resp, ensure_ascii=False)


def _safe_json(s: str) -> Dict[str, Any]:
    s = s.strip()
    try:
        return json.loads(s)
    except Exception:
        start, end = s.find("{"), s.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(s[start : end + 1])
            except Exception:
                pass
    return {}


class BedrockLLMClient:
    """Minimal Bedrock client used by the sanitizer. Returns a normalized dict.

    Supports passing either a model ID (e.g. 'anthropic.claude-3-haiku-20240229-v1:0')
    or an inference profile ARN
    ('arn:aws:bedrock:us-east-1:<acct>:inference-profile/us.anthropic.claude-3-5-haiku-20241022-v1:0').
    """

    def __init__(
        self,
        model_id: Optional[str] = None,
        *,
        region: Optional[str] = None,
        temperature: float = 0.0,
        max_tokens: int = 512,
        debug: bool = False,
    ) -> None:
        self.model_id = model_id or os.getenv(
            "BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240229-v1:0"
        )
        self.region = region or os.getenv(
            "AWS_REGION", os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        )
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.debug = debug

        self._runtime = boto3.client("bedrock-runtime", region_name=self.region)
        self._template = _load_prompt()

    def sanitize(
        self, raw: str, term_type: str, industries: List[str] | None = None
    ) -> Dict[str, Any]:
        payload = {
            "raw": raw,
            "term_type": term_type,
            "industries": industries or [],
        }
        prompt = self._template.format(**payload)

        if self.debug:
            log.debug("sanitize prompt (first 400 chars): %s", prompt[:400])

        messages = [
            {
                "role": "user",
                "content": [
                    {"text": prompt},
                ],
            }
        ]

        try:
            kwargs: Dict[str, Any] = {
                "messages": messages,
                "inferenceConfig": {
                    "temperature": self.temperature,
                    "maxTokens": self.max_tokens,
                },
            }

            model_id_to_use = self.model_id
            if self.model_id.startswith("arn:") and ":inference-profile/" in self.model_id:
                short = self.model_id.split("/")[
                    -1
                ]  # e.g. "us.anthropic.claude-3-5-haiku-20241022-v1:0"
                if short.startswith("us."):
                    short = short[3:]
                model_id_to_use = short
                if self.debug:
                    log.debug("derived modelId from inference profile ARN: %s", model_id_to_use)

            kwargs["modelId"] = model_id_to_use

            resp = self._runtime.converse(**kwargs)
        except ClientError as e:
            raise RuntimeError(f"Bedrock call failed: {e}") from e

        text = _extract_text(resp)
        if self.debug:
            log.debug("sanitize raw_text (first 800 chars): %s", text[:800])

        data = _safe_json(text)
        return {
            "canonical": data.get("canonical", raw),
            "synonyms": data.get("synonyms", []),
            "validated_type": data.get("validated_type", term_type),
            "confidence": float(data.get("confidence", 0.0)),
            "industries": data.get("industries", industries or []),
        }
