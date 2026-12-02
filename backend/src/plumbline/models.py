"""Chat and embedding models chosen by `provider:model` strings in the environment."""

from langchain.chat_models import init_chat_model
from langchain.embeddings import init_embeddings

from plumbline.core.settings import Settings


def _require(name: str, value: str | None) -> str:
    if not value:
        raise RuntimeError(f"{name} is not set; expected a 'provider:model' string")
    return value


def _options() -> dict:
    # e.g. http://host.docker.internal:11434 when Ollama runs outside the container.
    base_url = Settings.from_env().model_base_url
    return {"base_url": base_url} if base_url else {}


def chat_model():
    return init_chat_model(
        _require("PLUMBLINE_LLM", Settings.from_env().llm), **_options()
    )


def embeddings():
    return init_embeddings(
        _require("PLUMBLINE_EMBEDDINGS", Settings.from_env().embeddings), **_options()
    )


def judge_model():
    """Eval judge. Deliberately separate from PLUMBLINE_LLM so it never drifts with it."""
    return init_chat_model(
        _require("PLUMBLINE_JUDGE_LLM", Settings.from_env().judge_llm), **_options()
    )
