import ast
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import create_app
from plumbline.core.settings import InvalidSettingError, Settings
from plumbline.evals import runner
from plumbline.infra import models


@pytest.mark.parametrize(
    ("factory", "var"),
    [
        (models.chat_model, "PLUMBLINE_LLM"),
        (models.embeddings, "PLUMBLINE_EMBEDDINGS"),
        (models.judge_model, "PLUMBLINE_JUDGE_LLM"),
    ],
)
def test_missing_env_raises_named_error(monkeypatch, factory, var):
    monkeypatch.delenv(var, raising=False)

    with pytest.raises(RuntimeError, match=var):
        factory(Settings.from_env())


def _ollama_up() -> bool:
    try:
        urllib.request.urlopen("http://localhost:11434", timeout=1)
        return True
    except OSError:
        return False


@pytest.mark.llm
@pytest.mark.skipif(
    not (_ollama_up() and os.environ.get("PLUMBLINE_LLM", "").startswith("ollama:")),
    reason="needs Ollama on localhost:11434 and PLUMBLINE_LLM/EMBEDDINGS=ollama:*",
)
def test_ollama_roundtrip():
    assert (
        models.chat_model(Settings.from_env()).invoke("Reply with one word: ok").content
    )
    assert len(models.embeddings(Settings.from_env()).embed_query("hello")) > 0


@pytest.mark.parametrize(
    ("model_id", "kind", "expected"),
    [
        ("ollama:llama3.1:8b", "chat", "ollama_chat/llama3.1:8b"),
        (
            "ollama:nomic-embed-text:latest",
            "embedding",
            "ollama/nomic-embed-text:latest",
        ),
    ],
)
def test_ids_translate_on_the_first_colon(model_id, kind, expected):
    assert models.litellm_model(*models._provider("X", model_id), kind) == expected


def test_tagged_id_keeps_its_tag():
    assert models._provider("X", "ollama:qwen3:4b") == (
        models.PROVIDERS["ollama"],
        "qwen3:4b",
    )


def test_unknown_provider_fails_naming_the_supported_set(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "google_genai:gemini")

    with pytest.raises(
        InvalidSettingError,
        match="PLUMBLINE_LLM: unknown provider google_genai; supported: ollama",
    ):
        models.validate(Settings.from_env(), os.environ)


def test_unconfigured_models_are_not_validated(monkeypatch):
    for var in ("PLUMBLINE_LLM", "PLUMBLINE_EMBEDDINGS", "PLUMBLINE_JUDGE_LLM"):
        monkeypatch.delenv(var, raising=False)

    models.validate(Settings.from_env(), os.environ)


def test_missing_required_env_vars_are_named(monkeypatch):
    needy = models.Provider("c", "e", "http://x", required_env=("KEY_A", "KEY_B"))
    monkeypatch.setitem(models.PROVIDERS, "needy", needy)
    monkeypatch.setenv("PLUMBLINE_LLM", "needy:m")
    monkeypatch.setenv("KEY_A", "set")
    monkeypatch.delenv("KEY_B", raising=False)

    with pytest.raises(InvalidSettingError, match="PLUMBLINE_LLM: set KEY_B"):
        models.validate(Settings.from_env(), os.environ)


def test_app_startup_rejects_an_unknown_provider(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "google_genai:e")

    with (
        pytest.raises(InvalidSettingError, match="unknown provider google_genai"),
        TestClient(create_app()),
    ):
        pass


def test_eval_runner_rejects_an_unknown_provider(monkeypatch, capsys):
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:m")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "ollama:e")
    monkeypatch.setenv("PLUMBLINE_JUDGE_LLM", "google_genai:j")

    assert runner.main([]) == 2
    assert "unknown provider google_genai; supported: ollama" in capsys.readouterr().err


def _provider_branches(source: str) -> list[str]:
    """Provider names outside the PROVIDERS literal, and comparisons on the provider name."""
    tree = ast.parse(source)
    names = set(models.PROVIDERS)
    table = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Assign)
        and any(getattr(t, "id", "") == "PROVIDERS" for t in n.targets)
    ]
    inside = {id(c) for t in table for c in ast.walk(t)}
    docstrings = {
        id(n.body[0].value)
        for n in ast.walk(tree)
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
        and n.body
        and isinstance(n.body[0], ast.Expr)
    }
    found = []
    for n in ast.walk(tree):
        if (
            isinstance(n, ast.Constant)
            and isinstance(n.value, str)
            and id(n) not in inside
            and id(n) not in docstrings
            and any(name in n.value for name in names)
        ):
            found.append(f"literal {n.value!r}")
        if isinstance(n, ast.Compare) and any(
            getattr(x, "id", "") in {"provider", "provider_name"}
            for x in (n.left, *n.comparators)
        ):
            found.append("comparison on provider_name")
    return found


def test_infra_has_no_provider_branches():
    files = list(Path(models.__file__).parent.glob("*.py"))
    assert len(files) > 1

    for path in files:
        assert _provider_branches(path.read_text(encoding="utf-8")) == [], path.name


@pytest.mark.parametrize(
    ("snippet", "expected"),
    [
        (
            'if provider_name == "ollama":\n    pass',
            ["literal 'ollama'", "comparison on provider_name"],
        ),
        ('x = {"ollama": 1}', ["literal 'ollama'"]),
        (  # the form model_status.py used before it read the table
            'provider, _, name = llm.partition(":")\nreturn a if provider == "ollama" else b',
            ["literal 'ollama'", "comparison on provider_name"],
        ),
        (  # a roundabout comparison on the variable alone
            "if provider in OTHER:\n    pass",
            ["comparison on provider_name"],
        ),
        ("if provider_name in ('a', 'b'):\n    pass", ["comparison on provider_name"]),
        ('def f():\n    """About ollama."""\n', []),
    ],
)
def test_the_provider_branch_check_catches_ordinary_branches(snippet, expected):
    assert sorted(_provider_branches(snippet)) == sorted(expected)


class _FakeLiteLLM:
    """Stands in for `litellm.completion` / `litellm.embedding`; records the kwargs."""

    def __init__(self, monkeypatch):
        import litellm

        self.calls = []
        monkeypatch.setattr(litellm, "completion", self.completion)
        monkeypatch.setattr(litellm, "embedding", self.embedding)

    def completion(self, **kw):
        self.calls.append(kw)
        message = SimpleNamespace(content="hi")
        usage = SimpleNamespace(prompt_tokens=5, completion_tokens=2)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    def embedding(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(data=[{"embedding": [0.1, 0.2]} for _ in kw["input"]])


@pytest.fixture
def litellm_calls(monkeypatch):
    for var in ("PLUMBLINE_MODEL_BASE_URL",):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:llama3.1:8b")
    monkeypatch.setenv("PLUMBLINE_JUDGE_LLM", "ollama:qwen2.5:7b")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "ollama:nomic-embed-text:latest")
    return _FakeLiteLLM(monkeypatch)


def test_chat_call_pins_temperature_and_context_length(litellm_calls):
    reply = models.chat_model(Settings.from_env()).invoke("hello")

    assert litellm_calls.calls == [
        {
            "model": "ollama_chat/llama3.1:8b",
            "messages": [{"role": "user", "content": "hello"}],
            "temperature": 0,
            "api_base": "http://localhost:11434",
            "num_ctx": 4096,
        }
    ]
    assert reply == models.Reply("hi", models.Usage(5, 2))


def test_judge_call_pins_its_own_temperature(litellm_calls):
    models.judge_model(Settings.from_env()).invoke("grade")

    call = litellm_calls.calls[0]
    assert call["model"] == "ollama_chat/qwen2.5:7b"
    assert (call["temperature"], call["num_ctx"]) == (0.8, 4096)


def test_retry_message_list_maps_roles(litellm_calls):
    models.chat_model(Settings.from_env()).invoke(
        [("human", "q"), ("ai", "a"), ("human", "fix")]
    )

    assert litellm_calls.calls[0]["messages"] == [
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "a"},
        {"role": "user", "content": "fix"},
    ]


@pytest.mark.parametrize("factory", [models.chat_model, models.judge_model])
@pytest.mark.parametrize("prompt", ["ping", [("human", "ping")]])
def test_chat_judge_sweep_and_ping_get_the_same_shape(litellm_calls, factory, prompt):
    reply = factory(Settings.from_env()).invoke(prompt)

    assert (
        reply.content,
        reply.usage.prompt_tokens,
        reply.usage.completion_tokens,
    ) == (
        "hi",
        5,
        2,
    )


def test_embeddings_call_and_base_url_override(litellm_calls, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_MODEL_BASE_URL", "http://host.docker.internal:11434")
    emb = models.embeddings(Settings.from_env())

    assert emb.embed_documents(["a", "b"]) == [[0.1, 0.2], [0.1, 0.2]]
    assert emb.embed_query("q") == [0.1, 0.2]
    assert litellm_calls.calls[0] == {
        "model": "ollama/nomic-embed-text:latest",
        "input": ["a", "b"],
        "api_base": "http://host.docker.internal:11434",
    }
    assert litellm_calls.calls[1]["input"] == ["q"]


def _run_python(code: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "LITELLM_LOCAL_MODEL_COST_MAP"}
    return subprocess.run(
        [sys.executable, "-c", code],
        check=False,
        env=env,
        capture_output=True,
        text=True,
    )


def test_importing_the_app_makes_no_network_request_and_selects_the_bundled_price_map():
    result = _run_python(
        """
import socket, os

def deny(*a, **k):
    raise AssertionError("network")

socket.socket.connect = deny
socket.create_connection = deny
import plumbline.api.app, plumbline.evals.runner
from plumbline.infra import models

models._litellm()  # the lazy import the adapter does on its first call
print(os.environ["LITELLM_LOCAL_MODEL_COST_MAP"])
"""
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "True"
