"""Is the configured chat model usable? Reasons are a fixed set; nothing from the provider leaks."""

import logging
import os
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

import httpx

from plumbline import models

log = logging.getLogger(__name__)

NOT_CONFIGURED = "No model configured"
UNREACHABLE = "Model server not reachable"
NOT_INSTALLED = "Model not installed"
FAILED = "Model check failed"

# Ollama's default; PLUMBLINE_MODEL_BASE_URL overrides it.
_OLLAMA_URL = "http://localhost:11434"
_FALLBACK_TIMEOUT = 10


def _ollama(name: str) -> tuple[str, str | None]:
    base = os.environ.get("PLUMBLINE_MODEL_BASE_URL") or _OLLAMA_URL
    try:
        response = httpx.get(f"{base.rstrip('/')}/api/tags", timeout=2)
        response.raise_for_status()
        installed = {m["name"] for m in response.json()["models"]}
    except (httpx.ConnectError, httpx.TimeoutException):
        return "unavailable", UNREACHABLE
    # Ollama treats an untagged name as `<name>:latest`.
    wanted = name if ":" in name else f"{name}:latest"
    return ("active", None) if wanted in installed else ("unavailable", NOT_INSTALLED)


def _generate() -> tuple[str, str | None]:
    # ponytail: the worker thread is abandoned on timeout; fine for a 30 s-cached check.
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        pool.submit(lambda: models.chat_model().invoke("ping")).result(
            _FALLBACK_TIMEOUT
        )
    except FutureTimeout:
        return "unavailable", UNREACHABLE
    finally:
        pool.shutdown(wait=False)
    return "active", None


def check_chat_model() -> tuple[str, str | None]:
    """(status, reason) for `PLUMBLINE_LLM`: `active`, or `unavailable` with a fixed reason."""
    llm = os.environ.get("PLUMBLINE_LLM")
    if not llm:
        return "unavailable", NOT_CONFIGURED
    provider, _, name = llm.partition(":")
    try:
        return _ollama(name) if provider == "ollama" else _generate()
    except Exception:
        log.exception("chat model check failed")
        return "unavailable", FAILED
