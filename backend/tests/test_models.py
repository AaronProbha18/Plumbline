import ast
import os
import urllib.request
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from plumbline.api.app import create_app
from plumbline.core.settings import InvalidSettingError, Settings
from plumbline.evals import runner
from plumbline.infra import models


class _StubEmbeddings:
    def embed_query(self, text):
        return [0.0] * 4


def test_chat_model_uses_env_string(monkeypatch):
    monkeypatch.delenv("PLUMBLINE_MODEL_BASE_URL", raising=False)
    seen = []
    monkeypatch.setenv("PLUMBLINE_LLM", "fake:x")
    monkeypatch.setattr(
        models,
        "init_chat_model",
        lambda s, **kw: seen.append(s) or FakeListChatModel(responses=["hi"]),
    )

    assert models.chat_model(Settings.from_env()).invoke("hello").content == "hi"
    assert seen == ["fake:x"]


def test_embeddings_uses_env_string(monkeypatch):
    monkeypatch.delenv("PLUMBLINE_MODEL_BASE_URL", raising=False)
    seen = []
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:y")
    monkeypatch.setattr(
        models,
        "init_embeddings",
        lambda s: seen.append(s) or _StubEmbeddings(),
    )

    assert len(models.embeddings(Settings.from_env()).embed_query("hello")) == 4
    assert seen == ["fake:y"]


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


def test_base_url_is_forwarded_when_set(monkeypatch):
    seen = {}
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:m")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "ollama:e")
    monkeypatch.setenv("PLUMBLINE_MODEL_BASE_URL", "http://host.docker.internal:11434")
    monkeypatch.setattr(models, "init_chat_model", lambda s, **kw: seen.update(chat=kw))
    monkeypatch.setattr(models, "init_embeddings", lambda s, **kw: seen.update(emb=kw))

    models.chat_model(Settings.from_env())
    models.embeddings(Settings.from_env())

    expected = {"base_url": "http://host.docker.internal:11434"}
    assert seen == {"chat": {**expected, "temperature": 0}, "emb": expected}


def test_chat_model_temperature_is_zero_and_judge_has_no_override(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "ollama:m")
    monkeypatch.setenv("PLUMBLINE_JUDGE_LLM", "ollama:j")
    monkeypatch.delenv("PLUMBLINE_MODEL_BASE_URL", raising=False)
    seen = {}
    real = models.init_chat_model
    monkeypatch.setattr(
        models,
        "init_chat_model",
        lambda s, **kw: seen.update({s: kw}) or real(s, **kw),
    )

    chat = models.chat_model(Settings.from_env())
    models.judge_model(Settings.from_env())

    assert chat.temperature == 0  # real ChatOllama: confirms the pass-through
    assert seen["ollama:j"] == {}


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
    assert models.litellm_model("PLUMBLINE_LLM", model_id, kind) == expected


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
        models.validate(Settings.from_env())


def test_unconfigured_models_are_not_validated(monkeypatch):
    for var in ("PLUMBLINE_LLM", "PLUMBLINE_EMBEDDINGS", "PLUMBLINE_JUDGE_LLM"):
        monkeypatch.delenv(var, raising=False)

    models.validate(Settings.from_env())


def test_missing_required_env_vars_are_named(monkeypatch):
    needy = models.Provider("c", "e", "http://x", required_env=("KEY_A", "KEY_B"))
    monkeypatch.setitem(models.PROVIDERS, "needy", needy)
    monkeypatch.setenv("PLUMBLINE_LLM", "needy:m")
    monkeypatch.setenv("KEY_A", "set")
    monkeypatch.delenv("KEY_B", raising=False)

    with pytest.raises(InvalidSettingError, match="PLUMBLINE_LLM: set KEY_B"):
        models.validate(Settings.from_env())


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
            getattr(x, "id", "") == "provider_name" for x in (n.left, *n.comparators)
        ):
            found.append("comparison on provider_name")
    return found


def test_models_py_has_no_provider_branches():
    source = Path(models.__file__).read_text(encoding="utf-8")

    assert _provider_branches(source) == []


@pytest.mark.parametrize(
    ("snippet", "expected"),
    [
        (
            'if provider_name == "ollama":\n    pass',
            ["literal 'ollama'", "comparison on provider_name"],
        ),
        ('x = {"ollama": 1}', ["literal 'ollama'"]),
        ("if provider_name in ('a', 'b'):\n    pass", ["comparison on provider_name"]),
        ('def f():\n    """About ollama."""\n', []),
    ],
)
def test_the_provider_branch_check_catches_ordinary_branches(snippet, expected):
    assert sorted(_provider_branches(snippet)) == sorted(expected)
