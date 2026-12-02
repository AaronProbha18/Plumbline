"""The only reader of the environment. Build once at a composition root, pass down."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

LEGACY_PREFIX = "INSIGHT_RAG_"
NEW_PREFIX = "PLUMBLINE_"

# Matches the docker-compose `db` service defaults; local development only.
DEFAULT_DATABASE_URL = "postgresql://plumbline:plumbline@localhost:5432/plumbline"
# Core imports nothing from plumbline, so this repeats graph.DEFAULT_THRESHOLD;
# tests/test_settings.py asserts they match.
DEFAULT_ABSTAIN_THRESHOLD = 0.3
_ROOT = Path(__file__).parents[4]


class LegacyConfigError(RuntimeError): ...


class InvalidSettingError(ValueError):
    """An environment variable has an unusable value; the message never includes it."""


def check_legacy_env(environ: Mapping[str, str] = os.environ) -> None:
    """Raise LegacyConfigError naming PLUMBLINE_<X> for each INSIGHT_RAG_<X> set."""
    renames = [
        f"{name} -> {NEW_PREFIX}{name.removeprefix(LEGACY_PREFIX)}"
        for name in sorted(environ)
        if name.startswith(LEGACY_PREFIX)
    ]
    if renames:
        raise LegacyConfigError(
            "Old environment variables are no longer read. Rename: "
            + ", ".join(renames)
        )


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

    @classmethod
    def from_env(cls, environ: Mapping[str, str] = os.environ) -> "Settings":
        check_legacy_env(environ)
        raw = environ.get("PLUMBLINE_ABSTAIN_THRESHOLD", DEFAULT_ABSTAIN_THRESHOLD)
        try:
            threshold = float(raw)
        except ValueError:
            raise InvalidSettingError(
                "PLUMBLINE_ABSTAIN_THRESHOLD must be a number"
            ) from None
        return cls(
            database_url=environ.get("DATABASE_URL", DEFAULT_DATABASE_URL),
            llm=environ.get("PLUMBLINE_LLM") or None,
            embeddings=environ.get("PLUMBLINE_EMBEDDINGS") or None,
            judge_llm=environ.get("PLUMBLINE_JUDGE_LLM") or None,
            model_base_url=environ.get("PLUMBLINE_MODEL_BASE_URL") or None,
            abstain_threshold=threshold,
            eval_summary=Path(
                environ.get(
                    "PLUMBLINE_EVAL_SUMMARY",
                    _ROOT / "evals/reports/latest.summary.json",
                )
            ),
            samples_dir=Path(
                environ.get(
                    "PLUMBLINE_SAMPLES_DIR", _ROOT / "evals/connectors/pdf/corpus"
                )
            ),
            ui_dir=Path(environ["PLUMBLINE_UI_DIR"])
            if environ.get("PLUMBLINE_UI_DIR")
            else None,
        )
