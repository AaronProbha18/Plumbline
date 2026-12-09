import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app
from plumbline.infra import model_status


@pytest.fixture(autouse=True)
def _fresh_cache(monkeypatch):
    monkeypatch.setattr(model_status, "_cached", None)


@pytest.fixture
def calls(monkeypatch):
    calls = []

    def check(settings):
        calls.append(1)
        return "unavailable", model_status.UNREACHABLE

    monkeypatch.setattr(model_status, "check_chat_model", check)
    return calls


def test_cached_within_30s_and_refresh_bypasses(calls):
    client = TestClient(app)
    first = client.get("/models/chat/status")
    client.get("/models/chat/status")
    assert first.json() == {
        "status": "unavailable",
        "reason": "Model server not reachable",
    }
    assert len(calls) == 1

    client.get("/models/chat/status?refresh=true")
    assert len(calls) == 2


def test_cache_expires(calls, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(model_status.time, "monotonic", lambda: now[0])
    client = TestClient(app)
    client.get("/models/chat/status")
    now[0] += 31
    client.get("/models/chat/status")
    assert len(calls) == 2


def test_no_internals_in_response(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:m")
    monkeypatch.setenv("PLUMBLINE_MODEL_BASE_URL", "http://secret-host.invalid:1")
    body = TestClient(app).get("/models/chat/status").text
    assert "secret-host" not in body
    assert "http" not in body


def test_health_does_not_call_the_check(calls):
    TestClient(app).get("/health")
    assert calls == []
