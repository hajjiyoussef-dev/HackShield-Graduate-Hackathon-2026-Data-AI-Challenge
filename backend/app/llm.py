"""Optional structured responses from a locally configured Ollama service."""

from __future__ import annotations

import json
import logging
import os
from http.client import HTTPException
from urllib.request import Request, urlopen


LOGGER = logging.getLogger(__name__)


def model_enabled() -> bool:
    return bool(os.getenv("VERICLAIM_OLLAMA_MODEL", "").strip())


def generate_json(instructions: str, context: dict, schema: dict) -> dict | None:
    model = os.getenv("VERICLAIM_OLLAMA_MODEL", "").strip()
    if not model:
        return None
    url = os.getenv("VERICLAIM_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    request = Request(
        f"{url}/api/chat",
        data=json.dumps({
            "model": model,
            "stream": False,
            "format": schema,
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
            ],
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            envelope = json.loads(response.read(1024 * 1024))
        result = json.loads(envelope["message"]["content"])
    except (OSError, HTTPException, ValueError, KeyError, TypeError):
        LOGGER.warning("Ollama did not return a usable structured response")
        return None
    return result if isinstance(result, dict) else None
