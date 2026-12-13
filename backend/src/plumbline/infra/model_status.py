"""Is the configured chat model usable? Reasons are a fixed set; nothing from the provider leaks."""

import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

import httpx

from plumbline.core.settings import Settings
from plumbline.infra import models

log = logging.getLogger(__name__)

NOT_CONFIGURED = "No model configured"
UNREACHABLE = "Model server not reachable"
NOT_INSTALLED = "Model not installed"
FAILED = "Model check failed"

_FALLBACK_TIMEOUT = 10
_TTL = 30
_lock = threading.Lock()
_cached: tuple[float, tuple[str, str | None]] | None = None


# Ollama's /api/tags; a second provider needs its own probe in PROVIDERS.
def _list_models(
    name: str, entry: models.Provider, settings: Settings
) -> tuple[str, str | None]:
    # The provider's default address; PLUMBLINE_MODEL_BASE_URL overrides it.
    base = settings.model_base_url or entry.default_api_base
    try:
        response = httpx.get(f"{base.rstrip('/')}/api/tags", timeout=2)
        response.raise_for_status()
        installed = {m["name"] for m in response.json()["models"]}
    except (httpx.ConnectError, httpx.TimeoutException):
        return "unavailable", UNREACHABLE
    # Ollama treats an untagged name as `<name>:latest`.
    wanted = name if ":" in name else f"{name}:latest"
    return ("active", None) if wanted in installed else ("unavailable", NOT_INSTALLED)


# Status probes by the table's `status_probe` name; a provider without one gets a prompt.
_PROBES = {"list_models": _list_models}


def _generate(settings: Settings) -> tuple[str, str | None]:
    # ponytail: the worker thread is abandoned on timeout; fine for a 30 s-cached check.
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        pool.submit(lambda: models.chat_model(settings).invoke("ping")).result(
            _FALLBACK_TIMEOUT
        )
    except FutureTimeout:
        return "unavailable", UNREACHABLE
    finally:
        pool.shutdown(wait=False)
    return "active", None


def check_chat_model(settings: Settings) -> tuple[str, str | None]:
    """(status, reason) for `PLUMBLINE_LLM`: `active`, or `unavailable` with a fixed reason."""
    llm = settings.llm
    if not llm:
        return "unavailable", NOT_CONFIGURED
    provider_name, _, name = llm.partition(":")
    entry = models.PROVIDERS.get(provider_name)
    probe = _PROBES.get(entry.status_probe) if entry else None
    try:
        return probe(name, entry, settings) if probe else _generate(settings)
    # Deliberate: any failure becomes the fixed reason; details go to the log only.
    except Exception:
        log.exception("chat model check failed")
        return "unavailable", FAILED


def chat_status(settings: Settings, refresh: bool = False) -> dict[str, str | None]:
    """The check, cached 30 s per process; the lock keeps concurrent requests to one check."""
    global _cached
    with _lock:
        if refresh or _cached is None or time.monotonic() - _cached[0] >= _TTL:
            _cached = (time.monotonic(), check_chat_model(settings))
        status, reason = _cached[1]
    return {"status": status, "reason": reason}
