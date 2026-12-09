"""The only reader of the environment. Build once at a composition root, pass down."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

NEW_PREFIX = "PLUMBLINE_"

# LiteLLM reads this when it is imported, so it is set here, before any import of it:
# every entry point imports this module first. It keeps LiteLLM on its bundled price
# map instead of fetching one over the network.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

# Matches the docker-compose `db` service defaults; local development only.
DEFAULT_DATABASE_URL = "postgresql://plumbline:plumbline@127.0.0.1:5432/plumbline"
# Core imports nothing from plumbline, so this repeats graph.DEFAULT_THRESHOLD;
# tests/test_settings.py asserts they match.
DEFAULT_ABSTAIN_THRESHOLD = 0.3
DEFAULT_DB_POOL_MIN = 1
DEFAULT_DB_POOL_MAX = 5
_ROOT = Path(__file__).parents[4]


class InvalidSettingError(ValueError):
    """An environment variable has an unusable value; the message never includes it."""


def _get[T](environ: Mapping[str, str], name: str, default: T) -> str | T:
    """A value that is empty after strip() counts as unset."""
    value = environ.get(name, "")
    return value if value.strip() else default


def _pool_size(environ: Mapping[str, str], name: str, default: int) -> int:
    try:
        size = int(_get(environ, name, default))
    except ValueError:
        raise InvalidSettingError(f"{name} must be an integer") from None
    if size < 1:
        raise InvalidSettingError(f"{name} must be at least 1")
    return size


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    llm: str | None
    embeddings: str | None
    judge_llm: str | None
    model_base_url: str | None
    abstain_threshold: float
    eval_summary: Path
    samples_dir: Path
    ui_dir: Path | None
    db_pool_min: int = DEFAULT_DB_POOL_MIN
    db_pool_max: int = DEFAULT_DB_POOL_MAX
    # The variables the model providers need (names come from infra/models.PROVIDERS).
    environ: Mapping[str, str] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> "Settings":
        raw = _get(environ, "PLUMBLINE_ABSTAIN_THRESHOLD", DEFAULT_ABSTAIN_THRESHOLD)
        try:
            threshold = float(raw)
        except ValueError:
            raise InvalidSettingError(
                "PLUMBLINE_ABSTAIN_THRESHOLD must be a number"
            ) from None
        pool_min = _pool_size(environ, "PLUMBLINE_DB_POOL_MIN", DEFAULT_DB_POOL_MIN)
        pool_max = _pool_size(environ, "PLUMBLINE_DB_POOL_MAX", DEFAULT_DB_POOL_MAX)
        if pool_min > pool_max:
            raise InvalidSettingError(
                "PLUMBLINE_DB_POOL_MIN must not exceed PLUMBLINE_DB_POOL_MAX"
            )
        eval_summary = _get(
            environ,
            "PLUMBLINE_EVAL_SUMMARY",
            _ROOT / "evals/reports/latest.summary.json",
        )
        samples_dir = _get(
            environ, "PLUMBLINE_SAMPLES_DIR", _ROOT / "evals/connectors/pdf/corpus"
        )
        ui_dir = _get(environ, "PLUMBLINE_UI_DIR", None)
        return cls(
            database_url=_get(environ, "DATABASE_URL", DEFAULT_DATABASE_URL),
            llm=_get(environ, "PLUMBLINE_LLM", None),
            embeddings=_get(environ, "PLUMBLINE_EMBEDDINGS", None),
            judge_llm=_get(environ, "PLUMBLINE_JUDGE_LLM", None),
            model_base_url=_get(environ, "PLUMBLINE_MODEL_BASE_URL", None),
            abstain_threshold=threshold,
            eval_summary=Path(eval_summary),
            samples_dir=Path(samples_dir),
            ui_dir=Path(ui_dir) if ui_dir else None,
            db_pool_min=pool_min,
            db_pool_max=pool_max,
            environ=environ,
        )
