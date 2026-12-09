"""Findings behind the fixtures (checked against a running Ollama, not asserted from memory):
- GET {base}/api/tags returns {"models": [{"name": "llama3.1:8b", ...}, ...]}.
- An untagged name resolves to `<name>:latest` (/api/show of "llama3.1" says "llama3.1:latest not found").
- Ollama answered on http://localhost:11434, the default used when PLUMBLINE_MODEL_BASE_URL is unset.
UNVERIFIED: that langchain-ollama itself defaults to the same URL; the check does not rely on it.
"""

import httpx
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from plumbline import model_status
from plumbline.core.settings import Settings
from plumbline.infra import models

TAGS = {"models": [{"name": "llama3.1:8b"}, {"name": "nomic-embed-text:latest"}]}


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:llama3.1:8b")
    monkeypatch.delenv("PLUMBLINE_MODEL_BASE_URL", raising=False)


def _tags(monkeypatch, result):
    seen = []

    def get(url, timeout):
        seen.append((url, timeout))
        if isinstance(result, Exception):
            raise result
        return httpx.Response(200, json=result, request=httpx.Request("GET", url))

    monkeypatch.setattr(model_status.httpx, "get", get)
    return seen


def test_ollama_present(monkeypatch):
    seen = _tags(monkeypatch, TAGS)
    assert model_status.check_chat_model(Settings.from_env()) == ("active", None)
    assert seen == [("http://localhost:11434/api/tags", 2)]


def test_ollama_base_url_env(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_MODEL_BASE_URL", "http://host:1/")
    seen = _tags(monkeypatch, TAGS)
    model_status.check_chat_model(Settings.from_env())
    assert seen[0][0] == "http://host:1/api/tags"


def test_untagged_name_matches_latest(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:nomic-embed-text")
    _tags(monkeypatch, TAGS)
    assert model_status.check_chat_model(Settings.from_env()) == ("active", None)


def test_ollama_model_missing(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:qwen3:4b")
    _tags(monkeypatch, TAGS)
    assert model_status.check_chat_model(Settings.from_env()) == (
        "unavailable",
        "Model not installed",
    )


@pytest.mark.parametrize(
    "error", [httpx.ConnectError("http://secret:1"), httpx.ReadTimeout("t")]
)
def test_ollama_unreachable(monkeypatch, error):
    _tags(monkeypatch, error)
    assert model_status.check_chat_model(Settings.from_env()) == (
        "unavailable",
        "Model server not reachable",
    )


def test_ollama_other_error(monkeypatch):
    _tags(monkeypatch, {"unexpected": 1})
    assert model_status.check_chat_model(Settings.from_env()) == (
        "unavailable",
        "Model check failed",
    )


def test_no_model_configured(monkeypatch):
    monkeypatch.delenv("PLUMBLINE_LLM")
    assert model_status.check_chat_model(Settings.from_env()) == (
        "unavailable",
        "No model configured",
    )


def test_fallback_success(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "fake:x")
    monkeypatch.setattr(
        models, "chat_model", lambda s: FakeListChatModel(responses=["pong"])
    )
    assert model_status.check_chat_model(Settings.from_env()) == ("active", None)


def test_fallback_failure(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "fake:x")

    def boom(settings):
        raise RuntimeError("key sk-secret")

    monkeypatch.setattr(models, "chat_model", boom)
    assert model_status.check_chat_model(Settings.from_env()) == (
        "unavailable",
        "Model check failed",
    )
