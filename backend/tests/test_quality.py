import json
from pathlib import Path

import pytest

from plumbline.features.quality.service import GATED, load_quality

FIX = Path(__file__).parent / "fixtures" / "quality"
RUNNING = {"llm": "fake:chat", "embeddings": "fake:embed", "threshold": 0.3}


def load(name, running=RUNNING):
    return load_quality(FIX / f"{name}.json", running)


def test_both_pass():
    q = load("both_pass")
    assert q["state"] == "measured" and q["result"] == "PASS"
    assert q["run_at"] == "2026-11-25T09:00:00Z"
    assert q["models"] == {
        "chat": "fake:chat",
        "embeddings": "fake:embed",
        "judge": "fake:judge",
    }
    assert set(q["connectors"]) == {"pdf", "docx"}
    for c in q["connectors"].values():
        assert c["result"] == "PASS" and c["failed"] == []
        assert tuple(c["metrics"]) == GATED


def test_docx_fails_faithfulness():
    q = load("docx_fails_faithfulness")
    assert q["result"] == "FAIL"
    assert q["connectors"]["docx"]["failed"] == ["faithfulness"]
    assert q["connectors"]["pdf"]["failed"] == []


@pytest.mark.parametrize(
    "name", ["exit2", "sampled", "missing_field", "malformed", "nope"]
)
def test_not_measured(name):
    q = load(name)
    assert q == {"state": "not_measured", "eval_command": "uv run plumbline-eval"}


def test_config_matches():
    q = load("both_pass")
    assert q["config_matches"] is True and q["config_differences"] == []


@pytest.mark.parametrize(
    "change,name",
    [
        ({"llm": "other"}, "chat"),
        ({"embeddings": "other"}, "embeddings"),
        ({"threshold": 0.5}, "threshold"),
    ],
)
def test_config_difference(change, name):
    q = load("both_pass", {**RUNNING, **change})
    assert q["config_matches"] is False and q["config_differences"] == [name]


def test_judge_not_compared():
    # the runner's judge is fake:judge; running config has no judge key at all
    assert load("both_pass")["config_matches"] is True


@pytest.mark.parametrize("name", ["both_pass", "docx_fails_faithfulness"])
def test_no_internal_fields_leak(name):
    out = json.dumps(load(name))
    for leak in (
        "host", "git_commit", "report", "/secret", "latency_ms", "golden_version",
        "judge_agreement", "reason", "top_k", "duration_s", "extra_metric", "abc1234",
    ):  # fmt: skip
        assert leak not in out


def test_question_counts_pass_through():
    q = load("with_counts")
    assert q["connectors"]["pdf"]["answerable_questions"] == 30
    assert q["connectors"]["pdf"]["unanswerable_questions"] == 10
    assert q["connectors"]["docx"]["answerable_questions"] == 28


def test_retry_metrics_with_null_are_ignored(tmp_path):
    s = json.loads((FIX / "both_pass.json").read_text(encoding="utf-8"))
    for c in s["connectors"].values():
        c["metrics"].update(hit_rate=0.5, retry_rate=0.0, retry_rescue_rate=None)
    p = tmp_path / "summary.json"
    p.write_text(json.dumps(s), encoding="utf-8")

    assert load_quality(p, RUNNING) == load("both_pass")


def test_summary_without_counts_still_measures():
    q = load("both_pass")
    assert q["state"] == "measured"
    for c in q["connectors"].values():
        assert "answerable_questions" not in c and "unanswerable_questions" not in c


@pytest.mark.parametrize(
    "bad",
    [
        {"answerable_questions": -1},
        {"answerable_questions": 1.5},
        {"answerable_questions": "30"},
        {"answerable_questions": True},
        {"unanswerable_questions": None},
    ],
)
def test_invalid_count_leaves_both_out_and_stays_measured(tmp_path, bad):
    s = json.loads((FIX / "with_counts.json").read_text())
    s["connectors"]["pdf"].update(bad)
    path = tmp_path / "s.json"
    path.write_text(json.dumps(s))

    q = load_quality(path, RUNNING)

    assert q["state"] == "measured"
    assert set(q["connectors"]["pdf"]) == {"result", "failed", "metrics"}
    assert q["connectors"]["docx"]["answerable_questions"] == 28


def _broken(tmp_path, edit):
    s = json.loads((FIX / "both_pass.json").read_text(encoding="utf-8"))
    edit(s)
    p = tmp_path / "s.json"
    p.write_text(json.dumps(s), encoding="utf-8")
    return p


@pytest.mark.parametrize(
    "edit",
    [
        lambda s: s["connectors"]["pdf"].update(result="MAYBE"),
        lambda s: s["connectors"]["pdf"].update(failed="faithfulness"),
        lambda s: s["connectors"]["pdf"]["metrics"].update(correctness="0.9"),
        lambda s: s["connectors"]["pdf"]["metrics"].update(abstention=True),
        lambda s: s["connectors"]["pdf"]["metrics"].pop("faithfulness"),
        lambda s: s["models"].update(llm=None),
        lambda s: s.update(threshold="0.3"),
        lambda s: s.update(connectors={}),
        lambda s: s.update(started_at=1764061200),
        lambda s: s.pop("started_at"),
    ],
    ids=[
        "connector-result-unknown",
        "connector-failed-not-a-list",
        "metric-string",
        "metric-bool",
        "metric-missing",
        "model-not-a-string",
        "threshold-not-a-number",
        "no-connectors",
        "started-at-not-a-string",
        "started-at-missing",
    ],
)
def test_malformed_summary_is_not_measured(tmp_path, edit):
    assert load_quality(_broken(tmp_path, edit), RUNNING) == {
        "state": "not_measured",
        "eval_command": "uv run plumbline-eval",
    }


def test_invalid_json_is_not_measured(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("{not json", encoding="utf-8")

    assert load_quality(p, RUNNING)["state"] == "not_measured"
