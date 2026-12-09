import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from plumbline.api.app import app

FIX = Path(__file__).parent / "fixtures" / "quality"


@pytest.fixture
def get(monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "fake:chat")
    monkeypatch.setenv("PLUMBLINE_EMBEDDINGS", "fake:embed")
    monkeypatch.setenv("PLUMBLINE_ABSTAIN_THRESHOLD", "0.3")

    def _get(name):
        monkeypatch.setenv("PLUMBLINE_EVAL_SUMMARY", str(FIX / f"{name}.json"))
        r = TestClient(app).get("/quality")
        assert r.status_code == 200
        return r.json(), r.text

    return _get


def test_missing_file_is_not_measured(get):
    body, _ = get("nope")
    assert body == {"state": "not_measured", "eval_command": "uv run plumbline-eval"}


def test_measured_has_summary_fields_only(get):
    body, text = get("both_pass")
    assert body["state"] == "measured" and body["config_matches"] is True
    assert set(body["connectors"]) == {"pdf", "docx"}
    for leak in (
        "host",
        "git_commit",
        "report",
        "/secret",
        "confidence",
        "score",
        "chunk_id",
    ):
        assert leak not in text


def test_run_at_is_utc_with_z(get):
    _, text = get("both_pass")
    assert '"run_at":"2026-11-25T09:00:00Z"' in text


def test_unparsable_started_at_is_sent_as_stored(tmp_path, monkeypatch):
    summary = json.loads((FIX / "both_pass.json").read_text())
    summary["started_at"] = "yesterday"
    (tmp_path / "odd.json").write_text(json.dumps(summary))
    monkeypatch.setenv("PLUMBLINE_EVAL_SUMMARY", str(tmp_path / "odd.json"))

    r = TestClient(app).get("/quality")

    assert r.status_code == 200 and r.json()["run_at"] == "yesterday"


def test_docx_fails_faithfulness(get):
    body, _ = get("docx_fails_faithfulness")
    assert body["connectors"]["docx"]["failed"] == ["faithfulness"]


def test_different_chat_model_is_flagged(get, monkeypatch):
    monkeypatch.setenv("PLUMBLINE_LLM", "other:chat")
    body, _ = get("both_pass")
    assert body["config_differences"] == ["chat"]


def test_question_counts_are_in_the_entry_and_nothing_else_new(get):
    body, text = get("with_counts")
    assert set(body["connectors"]["pdf"]) == {
        "result",
        "failed",
        "metrics",
        "answerable_questions",
        "unanswerable_questions",
    }
    for leak in ("latency_ms", "golden_version", '"questions"', "/secret"):
        assert leak not in text


def test_old_summary_has_no_counts(get):
    body, _ = get("both_pass")
    assert "answerable_questions" not in body["connectors"]["pdf"]


def test_malformed_summary_is_not_measured_and_leaks_nothing(tmp_path, monkeypatch):
    summary = json.loads((FIX / "both_pass.json").read_text())
    summary["connectors"]["pdf"]["metrics"]["correctness"] = "0.9"
    path = tmp_path / "bad_summary.json"
    path.write_text(json.dumps(summary))
    monkeypatch.setenv("PLUMBLINE_EVAL_SUMMARY", str(path))

    r = TestClient(app).get("/quality")

    assert r.status_code == 200
    assert r.json() == {
        "state": "not_measured",
        "eval_command": "uv run plumbline-eval",
    }
    for leak in (
        "Traceback",
        "bad metrics",
        "ValueError",
        "KeyError",
        "bad_summary",
        str(tmp_path),
    ):
        assert leak not in r.text
