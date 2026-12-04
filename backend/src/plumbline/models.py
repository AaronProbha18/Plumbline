"""Chat and embedding models chosen by `provider:model` strings in the environment."""

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings

from plumbline.core.settings import Settings


def _require(name: str, value: str | None) -> str:
    if not value:
        raise RuntimeError(f"{name} is not set; expected a 'provider:model' string")
    return value


def _options(settings: Settings) -> dict:
    # e.g. http://host.docker.internal:11434 when Ollama runs outside the container.
    base_url = settings.model_base_url
    return {"base_url": base_url} if base_url else {}


def chat_model(settings: Settings):
    # Temperature 0 removes chat-side run-to-run variation (answer-generation-format).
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
