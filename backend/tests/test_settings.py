from pathlib import Path

import pytest

from plumbline.answering import graph
from plumbline.core.settings import InvalidSettingError, Settings

ROOT = Path(__file__).parents[2]


def test_defaults():
    s = Settings.from_env({})

    assert s.database_url == "postgresql://plumbline:plumbline@127.0.0.1:5432/plumbline"
    assert (s.llm, s.embeddings, s.judge_llm, s.model_base_url) == (None,) * 4
    assert s.abstain_threshold == 0.3
    assert s.eval_summary == ROOT / "evals/reports/latest.summary.json"
    assert s.samples_dir == ROOT / "evals/connectors/pdf/corpus"
    assert s.ui_dir is None
    assert (s.db_pool_min, s.db_pool_max) == (1, 5)


def test_threshold_default_matches_the_graph_default():
    assert Settings.from_env({}).abstain_threshold == graph.DEFAULT_THRESHOLD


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


def test_non_numeric_threshold_names_the_variable_not_the_value():
    with pytest.raises(InvalidSettingError) as exc:
        Settings.from_env({"PLUMBLINE_ABSTAIN_THRESHOLD": "hunter2"})

    assert "PLUMBLINE_ABSTAIN_THRESHOLD" in str(exc.value)
    assert "hunter2" not in str(exc.value)


def test_repr_hides_the_database_url():
    s = Settings.from_env({"DATABASE_URL": "postgresql://u:dummy-pass-123@h/d"})

    assert "dummy-pass-123" not in repr(s)


def test_pool_sizes_are_read():
    s = Settings.from_env({"PLUMBLINE_DB_POOL_MIN": "2", "PLUMBLINE_DB_POOL_MAX": "8"})

    assert (s.db_pool_min, s.db_pool_max) == (2, 8)


@pytest.mark.parametrize(
    ("environ", "name"),
    [
        ({"PLUMBLINE_DB_POOL_MIN": "0"}, "PLUMBLINE_DB_POOL_MIN"),
        ({"PLUMBLINE_DB_POOL_MAX": "0"}, "PLUMBLINE_DB_POOL_MAX"),
        ({"PLUMBLINE_DB_POOL_MIN": "hunter2"}, "PLUMBLINE_DB_POOL_MIN"),
        ({"PLUMBLINE_DB_POOL_MAX": "1.5"}, "PLUMBLINE_DB_POOL_MAX"),
        ({"PLUMBLINE_DB_POOL_MIN": "6"}, "PLUMBLINE_DB_POOL_MIN"),
        (
            {"PLUMBLINE_DB_POOL_MIN": "4", "PLUMBLINE_DB_POOL_MAX": "3"},
            "PLUMBLINE_DB_POOL_MIN",
        ),
    ],
)
def test_invalid_pool_sizes_name_the_variable_not_the_value(environ, name):
    with pytest.raises(InvalidSettingError) as exc:
        Settings.from_env(environ)

    assert name in str(exc.value)
    assert "hunter2" not in str(exc.value)


@pytest.mark.parametrize("empty", ["", "   "])
@pytest.mark.parametrize(
    "name",
    [
        "DATABASE_URL",
        "PLUMBLINE_ABSTAIN_THRESHOLD",
        "PLUMBLINE_EVAL_SUMMARY",
        "PLUMBLINE_SAMPLES_DIR",
        "PLUMBLINE_DB_POOL_MIN",
        "PLUMBLINE_DB_POOL_MAX",
    ],
)
def test_empty_values_with_a_default_load_the_default(name, empty):
    assert Settings.from_env({name: empty}) == Settings.from_env({})


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("PLUMBLINE_ABSTAIN_THRESHOLD", "PLUMBLINE_ABSTAIN_THRESHOLD must be a number"),
        ("PLUMBLINE_DB_POOL_MIN", "PLUMBLINE_DB_POOL_MIN must be an integer"),
        ("PLUMBLINE_DB_POOL_MAX", "PLUMBLINE_DB_POOL_MAX must be an integer"),
    ],
)
def test_non_empty_invalid_values_still_fail(name, message):
    with pytest.raises(InvalidSettingError, match=message):
        Settings.from_env({name: "abc"})


@pytest.mark.parametrize(
    ("name", "field"),
    [
        ("PLUMBLINE_LLM", "llm"),
        ("PLUMBLINE_EMBEDDINGS", "embeddings"),
        ("PLUMBLINE_JUDGE_LLM", "judge_llm"),
        ("PLUMBLINE_MODEL_BASE_URL", "model_base_url"),
        ("PLUMBLINE_UI_DIR", "ui_dir"),
    ],
)
def test_whitespace_only_values_without_a_default_count_as_unset(name, field):
    assert getattr(Settings.from_env({name: "   "}), field) is None
