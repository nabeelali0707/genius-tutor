"""
Thin async client for the Hugging Face serverless Inference API.

Exposes `query_huggingface(prompt, ...) -> str`, which POSTs the prompt to
HF_API_URL and returns the generated text. Every failure mode (missing key,
timeout, HTTP error, unexpected body) is raised as `HuggingFaceError` so the
graph nodes have a single exception type to catch before falling back.
"""

import logging
import os
from typing import Any, Optional

import httpx

logger = logging.getLogger(__name__)

DEFAULT_HF_API_URL = (
    "https://api-inference.huggingface.co/models/mistralai/Mistral-7B-Instruct-v0.3"
)
REQUEST_TIMEOUT_SECONDS = 10.0

# Shared client, created lazily on first use and closed on app shutdown so that
# connections are pooled across requests instead of re-dialing HF every time.
_client: Optional[httpx.AsyncClient] = None


class HuggingFaceError(RuntimeError):
    """Raised for any failure while talking to the Hugging Face Inference API."""


def get_api_url() -> str:
    """Return the configured HF endpoint (read at call time so .env reloads apply)."""
    return os.getenv("HF_API_URL", DEFAULT_HF_API_URL)


def get_api_key() -> str:
    """Return the configured HF token, or an empty string when unset."""
    return (os.getenv("HF_API_KEY") or "").strip()


def is_configured() -> bool:
    """True when a plausible HF token is present (placeholder values don't count)."""
    key = get_api_key()
    return bool(key) and not key.startswith("hf_xxxx")


async def get_client() -> httpx.AsyncClient:
    """Return the shared AsyncClient, creating it on first use."""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=httpx.Timeout(REQUEST_TIMEOUT_SECONDS))
    return _client


async def close_client() -> None:
    """Close the shared AsyncClient. Called from the FastAPI shutdown hook."""
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None


def _extract_generated_text(payload: Any) -> str:
    """
    Pull the generated string out of an HF response body.

    HF normally returns `[{"generated_text": "..."}]`, but some deployments return
    a bare object or a `{"error": "..."}` envelope, so handle each shape.
    """
    if isinstance(payload, list) and payload:
        first = payload[0]
        if isinstance(first, dict) and "generated_text" in first:
            return str(first["generated_text"])
        if isinstance(first, str):
            return first
    if isinstance(payload, dict):
        if "generated_text" in payload:
            return str(payload["generated_text"])
        if "error" in payload:
            raise HuggingFaceError(f"Hugging Face returned an error: {payload['error']}")
    raise HuggingFaceError(f"Unexpected Hugging Face response shape: {payload!r}")


async def query_huggingface(
    prompt: str,
    *,
    max_new_tokens: int = 300,
    temperature: float = 0.1,
) -> str:
    """
    Send `prompt` to the Hugging Face model and return the generated text.

    Raises `HuggingFaceError` on any failure so callers can fall back cleanly.
    """
    if not is_configured():
        raise HuggingFaceError("HF_API_KEY is not configured.")

    url = get_api_url()
    headers = {
        "Authorization": f"Bearer {get_api_key()}",
        "Content-Type": "application/json",
    }
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": max_new_tokens,
            "temperature": temperature,
            "return_full_text": False,
        },
        # Ask HF to block while a cold model loads rather than 503-ing immediately.
        "options": {"wait_for_model": True},
    }

    client = await get_client()
    try:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()
    except httpx.TimeoutException as exc:
        raise HuggingFaceError(f"Hugging Face request timed out after "
                               f"{REQUEST_TIMEOUT_SECONDS}s") from exc
    except httpx.HTTPStatusError as exc:
        raise HuggingFaceError(
            f"Hugging Face returned HTTP {exc.response.status_code}: {exc.response.text[:200]}"
        ) from exc
    except httpx.HTTPError as exc:
        raise HuggingFaceError(f"Hugging Face request failed: {exc}") from exc
    except ValueError as exc:  # json() failed
        raise HuggingFaceError("Hugging Face returned a non-JSON body.") from exc

    text = _extract_generated_text(body).strip()
    if not text:
        raise HuggingFaceError("Hugging Face returned an empty completion.")

    logger.debug("HF completion (%d chars): %s", len(text), text[:200])
    return text
