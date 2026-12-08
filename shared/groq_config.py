"""Shared Groq API key validation, model availability resolution, and retry helpers."""

import os
import time
from functools import lru_cache
from typing import Callable, TypeVar

from groq import Groq

T = TypeVar("T")

PREFERRED_FALLBACK_MODELS = (
    "qwen/qwen3.8-27b",
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
)


def get_groq_api_key() -> str:
    """Return configured GROQ_API_KEY or raise a clear configuration error."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        raise RuntimeError("GROQ_API_KEY is not configured in .env / environment.")
    return api_key


def run_with_retries(fn: Callable[[], T], attempts: int = 3, delay_seconds: float = 1.5) -> T:
    """Retry transient network/TLS/rate-limit errors without disabling TLS checks."""
    last_exc: Exception | None = None
    for idx in range(1, attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            msg = str(exc).lower()
            is_transient = any(
                token in msg
                for token in (
                    "connection error",
                    "certificate_verify_failed",
                    "timed out",
                    "rate limit",
                    "429",
                    "502",
                    "503",
                )
            )
            if not is_transient or idx == attempts:
                raise
            print(f"[GROQ] Transient error on attempt {idx}/{attempts} ({exc}); retrying in {delay_seconds}s...")
            time.sleep(delay_seconds)
    assert last_exc is not None
    raise last_exc


@lru_cache(maxsize=4)
def resolve_groq_model(preferred_model: str, api_key: str) -> str:
    """Return preferred_model if accessible on this Groq key, else pick an active fallback."""
    client = Groq(api_key=api_key)
    try:
        available_ids = run_with_retries(
            lambda: {m.id for m in client.models.list().data},
            attempts=3,
            delay_seconds=1.0,
        )
    except Exception as exc:
        print(f"[GROQ] Could not list models ({exc}); proceeding with {preferred_model!r}")
        return preferred_model

    if preferred_model in available_ids:
        return preferred_model

    for candidate in PREFERRED_FALLBACK_MODELS:
        if candidate in available_ids:
            print(
                f"[GROQ] Model {preferred_model!r} is not available on this Groq key; "
                f"falling back to {candidate!r}."
            )
            return candidate

    return preferred_model
