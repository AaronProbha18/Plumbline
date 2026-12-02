from pathlib import Path

import pytest

from plumbline import db, graph
from plumbline.core.settings import (
    InvalidSettingError,
    LegacyConfigError,
    Settings,
)

ROOT = Path(__file__).parents[2]


def test_defaults():
    s = Settings.from_env({})

    assert s.database_url == "postgresql://plumbline:plumbline@localhost:5432/plumbline"
    assert (s.llm, s.embeddings, s.judge_llm, s.model_base_url) == (None,) * 4
    assert s.abstain_threshold == 0.3
    assert s.eval_summary == ROOT / "evals/reports/latest.summary.json"
    assert s.samples_dir == ROOT / "evals/connectors/pdf/corpus"
    assert s.ui_dir is None


def test_defaults_match_the_modules_that_still_hold_them():
    s = Settings.from_env({})

    assert s.database_url == db.DEFAULT_DATABASE_URL
    assert s.abstain_threshold == graph.DEFAULT_THRESHOLD


def test_values_are_read():
    s = Settings.from_env(
        {
            "DATABASE_URL": "postgresql://u@h/d",
            "PLUMBLINE_LLM": "ollama:a",
            "PLUMBLINE_EMBEDDINGS": "ollama:b",
            "PLUMBLINE_JUDGE_LLM": "ollama:c",
            "PLUMBLINE_MODEL_BASE_URL": "http://m",
            "PLUMBLINE_ABSTAIN_THRESHOLD": "0.5",
            "PLUMBLINE_EVAL_SUMMARY": "s.json",
            "PLUMBLINE_SAMPLES_DIR": "samples",
            "PLUMBLINE_UI_DIR": "ui",
        }
    )

    assert s.database_url == "postgresql://u@h/d"
    assert (s.llm, s.embeddings, s.judge_llm) == ("ollama:a", "ollama:b", "ollama:c")
    assert s.model_base_url == "http://m"
    assert s.abstain_threshold == 0.5
    assert (s.eval_summary, s.samples_dir, s.ui_dir) == (
        Path("s.json"),
        Path("samples"),
        Path("ui"),
    )


def test_empty_model_values_count_as_unset():
    assert Settings.from_env({"PLUMBLINE_LLM": ""}).llm is None


def test_legacy_variable_text_is_unchanged():
    with pytest.raises(LegacyConfigError) as exc:
        Settings.from_env({"INSIGHT_RAG_LLM": "x", "INSIGHT_RAG_UI_DIR": "y"})

    assert str(exc.value) == (
        "Old environment variables are no longer read. Rename: "
        "INSIGHT_RAG_LLM -> PLUMBLINE_LLM, INSIGHT_RAG_UI_DIR -> PLUMBLINE_UI_DIR"
    )


def test_non_numeric_threshold_names_the_variable_not_the_value():
    with pytest.raises(InvalidSettingError) as exc:
        Settings.from_env({"PLUMBLINE_ABSTAIN_THRESHOLD": "hunter2"})

    assert "PLUMBLINE_ABSTAIN_THRESHOLD" in str(exc.value)
    assert "hunter2" not in str(exc.value)


def test_repr_hides_the_database_url():
    s = Settings.from_env({"DATABASE_URL": "postgresql://u:dummy-pass-123@h/d"})

    assert "dummy-pass-123" not in repr(s)
