"""Chat and embedding models chosen by `provider:model` strings in the environment."""

from dataclasses import dataclass, field
from typing import Any

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings

from plumbline.core.settings import InvalidSettingError, Settings


@dataclass(frozen=True)
class Provider:
    """Everything provider-specific. The rest of this module never names a provider."""

    chat_prefix: str  # LiteLLM prefix for chat calls
    embedding_prefix: str  # LiteLLM prefix for embedding calls
    default_api_base: str
    chat_params: dict[str, Any] = field(default_factory=dict)  # extra chat parameters
    required_env: tuple[str, ...] = ()  # variable names only


# The supported set. A provider enters with a documented LiteLLM prefix and a unit test.
PROVIDERS = {
    "ollama": Provider(
        chat_prefix="ollama_chat",  # /api/chat, as LangChain's ChatOllama calls
        embedding_prefix="ollama",
        default_api_base="http://localhost:11434",
        chat_params={"num_ctx": 4096},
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


def validate(settings: Settings) -> None:
    """Startup check of every configured model id: provider in the table, env vars set."""
    for setting, model_id in (
        ("PLUMBLINE_LLM", settings.llm),
        ("PLUMBLINE_EMBEDDINGS", settings.embeddings),
        ("PLUMBLINE_JUDGE_LLM", settings.judge_llm),
    ):
        if not model_id:
            continue
        entry, _ = _provider(setting, model_id)
        missing = [v for v in entry.required_env if not settings.environ.get(v)]
        if missing:
            raise InvalidSettingError(f"{setting}: set {', '.join(missing)}")


def _require(name: str, value: str | None) -> str:
    if not value:
        raise RuntimeError(f"{name} is not set; expected a 'provider:model' string")
    return value


def _options(settings: Settings) -> dict:
    # e.g. http://host.docker.internal:11434 when Ollama runs outside the container.
    base_url = settings.model_base_url
    return {"base_url": base_url} if base_url else {}


def chat_model(settings: Settings):
    # Temperature 0: no chat-side run-to-run variation.
    return init_chat_model(
        _require("PLUMBLINE_LLM", settings.llm), temperature=0, **_options(settings)
    )


def embeddings(settings: Settings):
    return init_embeddings(
        _require("PLUMBLINE_EMBEDDINGS", settings.embeddings), **_options(settings)
    )


def judge_model(settings: Settings):
    """Eval judge. Deliberately separate from PLUMBLINE_LLM so it never drifts with it."""
    return init_chat_model(
        _require("PLUMBLINE_JUDGE_LLM", settings.judge_llm), **_options(settings)
    )
