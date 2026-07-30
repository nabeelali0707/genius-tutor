"""Utility package: the Hugging Face client and the demo fallback cache."""

from .fallback import DEMO_INPUT, get_fallback, is_demo_mode, load_fallbacks
from .huggingface import HuggingFaceError, close_client, is_configured, query_huggingface

__all__ = [
    "DEMO_INPUT",
    "HuggingFaceError",
    "close_client",
    "get_fallback",
    "is_configured",
    "is_demo_mode",
    "load_fallbacks",
    "query_huggingface",
]
