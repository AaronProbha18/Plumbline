"""Chat and embedding models chosen by `provider:model` strings in the environment."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from plumbline.core.settings import InvalidSettingError, Settings


@dataclass(frozen=True)
class Provider:
    """Everything provider-specific. The rest of this module never names a provider."""

    chat_prefix: str  # LiteLLM prefix for chat calls
    embedding_prefix: str  # LiteLLM prefix for embedding calls
    default_api_base: str
    chat_params: dict[str, Any] = field(default_factory=dict)  # extra chat parameters
    required_env: tuple[str, ...] = ()  # variable names only
    status_probe: str | None = (
        None  # how infra/model_status.py checks it; None: a prompt
    )


# The supported set. A provider enters with a documented LiteLLM prefix and a unit test.
PROVIDERS = {
    "ollama": Provider(
        chat_prefix="ollama_chat",  # /api/chat, as LangChain's ChatOllama calls
        embedding_prefix="ollama",
        default_api_base="http://localhost:11434",
        chat_params={"num_ctx": 4096},
        status_probe="list_models",
    ),
}


def _provider(setting: str, model_id: str) -> tuple[Provider, str]:
    """The table entry and the model name for a `provider:model` id (first colon)."""
    provider_name, _, model = model_id.partition(":")
    entry = PROVIDERS.get(provider_name)
    if entry is None:
        raise InvalidSettingError(
            f"{setting}: unknown provider {provider_name}; "
            f"supported: {', '.join(PROVIDERS)}"
        )
    return entry, model


def litellm_model(setting: str, model_id: str, kind: str) -> str:
    """`provider:model` to LiteLLM's `prefix/model`; kind is `chat` or `embedding`."""
    entry, model = _provider(setting, model_id)
    prefix = entry.chat_prefix if kind == "chat" else entry.embedding_prefix
    return f"{prefix}/{model}"


def validate(settings: Settings, environ: Mapping[str, str]) -> None:
    """Startup check of every configured model id: provider in the table, env vars set.

    The caller (a composition root) passes the environment; this module never reads it.
    """
    for setting, model_id in (
        ("PLUMBLINE_LLM", settings.llm),
        ("PLUMBLINE_EMBEDDINGS", settings.embeddings),
        ("PLUMBLINE_JUDGE_LLM", settings.judge_llm),
    ):
        if not model_id:
            continue
        entry, _ = _provider(setting, model_id)
        missing = [v for v in entry.required_env if not environ.get(v)]
        if missing:
            raise InvalidSettingError(f"{setting}: set {', '.join(missing)}")


def _require(name: str, value: str | None) -> str:
    if not value:
        raise RuntimeError(f"{name} is not set; expected a 'provider:model' string")
    return value


# Request parameters pinned to what LangChain effectively sent (design.md, task 1.2),
# set on every call so a library upgrade cannot change them.
CHAT_TEMPERATURE = 0  # no chat-side run-to-run variation
# Ollama's built-in default, which the judge got when LangChain sent none (design.md).
JUDGE_TEMPERATURE = 0.8

# The graph's retry uses LangChain's role names.
_ROLES = {"human": "user", "ai": "assistant"}


@dataclass(frozen=True)
class Usage:
    prompt_tokens: int
    completion_tokens: int


@dataclass(frozen=True)
class Reply:
    content: str
    usage: Usage


def _litellm():
    # Imported on first call, not at module load, so importing the app stays offline.
    # LiteLLM reads this when imported: keep it on its bundled price map, no fetch.
    # The one environment access in infra (tests/test_boundaries.py allows this line).
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    return litellm


def _api_base(entry: Provider, settings: Settings) -> str:
    # e.g. http://host.docker.internal:11434 when Ollama runs outside the container.
    return settings.model_base_url or entry.default_api_base


class ChatModel:
    """`invoke(str | [(role, text), ...])` -> `Reply`, through LiteLLM."""

    def __init__(
        self, setting: str, model_id: str, temperature: float, settings: Settings
    ):
        entry, _ = _provider(setting, model_id)
        self._model = litellm_model(setting, model_id, "chat")
        self._params = {
            "temperature": temperature,
            "api_base": _api_base(entry, settings),
            **entry.chat_params,
        }

    def invoke(self, prompt: str | list[tuple[str, str]]) -> Reply:
        if isinstance(prompt, str):
            prompt = [("user", prompt)]
        messages = [{"role": _ROLES.get(r, r), "content": t} for r, t in prompt]
        response = _litellm().completion(
            model=self._model, messages=messages, **self._params
        )
        usage = response.usage
        return Reply(
            response.choices[0].message.content or "",
            Usage(usage.prompt_tokens, usage.completion_tokens),
        )


class Embeddings:
    def __init__(self, setting: str, model_id: str, settings: Settings):
        entry, _ = _provider(setting, model_id)
        self._model = litellm_model(setting, model_id, "embedding")
        self._api_base = _api_base(entry, settings)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        response = _litellm().embedding(
            model=self._model, input=texts, api_base=self._api_base
        )
        return [d["embedding"] for d in response.data]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


def chat_model(settings: Settings) -> ChatModel:
    return ChatModel(
        "PLUMBLINE_LLM",
        _require("PLUMBLINE_LLM", settings.llm),
        CHAT_TEMPERATURE,
        settings,
    )


def embeddings(settings: Settings) -> Embeddings:
    return Embeddings(
        "PLUMBLINE_EMBEDDINGS",
        _require("PLUMBLINE_EMBEDDINGS", settings.embeddings),
        settings,
    )


def judge_model(settings: Settings) -> ChatModel:
    """Eval judge. Deliberately separate from PLUMBLINE_LLM so it never drifts with it."""
    return ChatModel(
        "PLUMBLINE_JUDGE_LLM",
        _require("PLUMBLINE_JUDGE_LLM", settings.judge_llm),
        JUDGE_TEMPERATURE,
        settings,
    )
