"""Closed response sets stay in step with what closes them (CHECKs and producers)."""

import ast
import re
import time
from pathlib import Path
from typing import get_args

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import FakeListChatModel

import plumbline
from plumbline.api.app import app
from plumbline.core.errors import PlumblineError
from plumbline.core.settings import Settings
from plumbline.core.vocab import ErrorCode, FeedbackReason
from plumbline.features.feedback.schemas import FeedbackRequest
from plumbline.features.feedback.service import record_answer, save_feedback
from plumbline.features.jobs.schemas import JobKind, JobState
from plumbline.features.quality.schemas import EvalResult
from plumbline.features.quality.service import load_quality
from plumbline.features.system.schemas import HealthResponse, ModelStatus
from plumbline.features.unanswered.schemas import DismissalReason, UnansweredReason
from plumbline.features.unanswered.service import list_groups
from plumbline.infra import model_status, models

QUALITY = Path(__file__).parent / "fixtures" / "quality"
RUNNING = {"llm": "fake:chat", "embeddings": "fake:embed", "threshold": 0.3}


@pytest.fixture
def conn(migrate, database_url):
    migrate()
    with psycopg.connect(database_url, autocommit=True) as c:
        yield c


def check_values(conn, table: str, column: str) -> set[str]:
    """The quoted values of the CHECK on `table.column`, from pg_get_constraintdef."""
    defs = [
        d
        for (d,) in conn.execute(
            "SELECT pg_get_constraintdef(oid) FROM pg_constraint"
            " WHERE contype = 'c' AND conrelid = %s::regclass",
            (table,),
        )
    ]
    # Postgres renders IN (...) as `col = ANY (ARRAY['a'::text, ...])`, and a
    # one-value IN as `col = 'a'::text`; either way the column is compared with `=`.
    # The feedback CHECK `reason IS NULL OR rating = 'down'` has no `reason = `.
    found = [d for d in defs if re.search(rf"\({column} = ", d)]
    assert len(found) == 1, (table, column, defs)
    return set(re.findall(r"'([^']*)'::text", found[0]))


@pytest.mark.db
@pytest.mark.parametrize(
    ("table", "column", "values"),
    [
        ("jobs", "kind", set(get_args(JobKind))),
        ("jobs", "state", set(get_args(JobState))),
        ("feedback", "reason", set(get_args(FeedbackReason))),
        ("unanswered_questions", "dismissal_reason", set(get_args(DismissalReason))),
    ],
)
def test_check_matches_the_set(conn, table, column, values):
    assert check_values(conn, table, column) == values


@pytest.mark.db
def test_unanswered_reason_values(conn):
    def answer(question, abstained):
        return record_answer(
            conn,
            question,
            {"answer": "x", "citations": [], "abstained": abstained},
            chat_model="m",
            embedding_model="e",
            threshold=0.3,
            scope=None,
        )

    answer("Refused?", True)
    save_feedback(
        conn,
        FeedbackRequest(answer_id=answer("Wrong?", False), rating="down"),
    )

    reasons = {i["reason"] for i in list_groups(conn, None, False)["items"]}

    assert reasons == set(get_args(UnansweredReason))


def _subclasses(cls):
    for sub in cls.__subclasses__():
        yield sub
        yield from _subclasses(sub)


def test_every_error_code_is_in_the_closed_set():
    codes = {e.code for e in _subclasses(PlumblineError) if e.code}

    assert codes == set(get_args(ErrorCode))


@pytest.mark.parametrize("name", ["both_pass", "docx_fails_faithfulness"])
def test_quality_results(name):
    q = load_quality(QUALITY / f"{name}.json", RUNNING)

    assert q["result"] in set(get_args(EvalResult))
    assert {c["result"] for c in q["connectors"].values()} <= set(get_args(EvalResult))


def _ollama(monkeypatch, result):
    def get(url, timeout):
        if isinstance(result, Exception):
            raise result
        return httpx.Response(200, json=result, request=httpx.Request("GET", url))

    monkeypatch.setattr(model_status.httpx, "get", get)


def _fake_model(monkeypatch, model):
    def chat_model(settings):
        if isinstance(model, Exception):
            raise model
        return model

    monkeypatch.setattr(models, "chat_model", chat_model)


def _hang(monkeypatch):
    class Slow:
        def invoke(self, _):
            time.sleep(0.3)

    monkeypatch.setattr(model_status, "_FALLBACK_TIMEOUT", 0.05)
    _fake_model(monkeypatch, Slow())


TAGS = {"models": [{"name": "llama3.1:8b"}]}
MODEL_BRANCHES = {
    "not configured": (None, lambda mp: None),
    "ollama installed": ("ollama:llama3.1:8b", lambda mp: _ollama(mp, TAGS)),
    "ollama not installed": ("ollama:qwen3:4b", lambda mp: _ollama(mp, TAGS)),
    "ollama unreachable": (
        "ollama:llama3.1:8b",
        lambda mp: _ollama(mp, httpx.ConnectError("x")),
    ),
    "ollama check fails": (
        "ollama:llama3.1:8b",
        lambda mp: _ollama(mp, {"unexpected": 1}),
    ),
    "generic ok": (
        "fake:x",
        lambda mp: _fake_model(mp, FakeListChatModel(responses=["pong"])),
    ),
    "generic unreachable": ("fake:x", lambda mp: _hang(mp)),
    "generic raises": ("fake:x", lambda mp: _fake_model(mp, RuntimeError("boom"))),
}


@pytest.mark.parametrize("branch", MODEL_BRANCHES)
def test_model_status_values(monkeypatch, branch):
    llm, setup = MODEL_BRANCHES[branch]
    if llm:
        monkeypatch.setenv("PLUMBLINE_LLM", llm)
    else:
        monkeypatch.delenv("PLUMBLINE_LLM", raising=False)
    monkeypatch.delenv("PLUMBLINE_MODEL_BASE_URL", raising=False)
    setup(monkeypatch)

    status, _ = model_status.check_chat_model(Settings.from_env())

    assert status in get_args(ModelStatus.model_fields["status"].annotation)


def test_health_status_is_ok():
    assert TestClient(app).get("/health").json()["status"] in get_args(
        HealthResponse.model_fields["status"].annotation
    )


FEATURES = Path(plumbline.__file__).parent / "features"


def _field_type_names(schemas: str, cls: str, field: str) -> set[str]:
    """Names in the annotation of `cls.field`, read from the source, not from typing."""
    tree = ast.parse((FEATURES / schemas / "schemas.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and stmt.target.id == field:
                    return {
                        n.id
                        for n in ast.walk(stmt.annotation)
                        if isinstance(n, ast.Name)
                    }
    raise AssertionError(f"{cls}.{field} not found")


def test_shared_sets_are_defined_once():
    # `typing` caches Literal types, so a copy with the same values can be the same
    # object: compare the source, not the types.
    sources = {p: p.read_text(encoding="utf-8") for p in FEATURES.glob("*/schemas.py")}
    # FeedbackReason is spelled in core/vocab.py only.
    for value in ("wrong_source", "should_have_answered"):
        assert not [p for p, t in sources.items() if value in t], value
    spelled = [p for p, t in sources.items() if "not_a_problem" in t]  # DismissalReason
    assert spelled == [FEATURES / "unanswered" / "schemas.py"]
    assert sources[spelled[0]].count("not_a_problem") == 1


def test_request_and_response_name_the_shared_set():
    assert "FeedbackReason" in _field_type_names(
        "feedback", "FeedbackRequest", "reason"
    )
    assert "FeedbackReason" in _field_type_names(
        "unanswered", "UnansweredItem", "feedback_reason"
    )
    assert "DismissalReason" in _field_type_names(
        "unanswered", "DismissRequest", "reason"
    )
    assert "DismissalReason" in _field_type_names(
        "unanswered", "UnansweredItem", "dismissal_reason"
    )
    # A local `FeedbackReason = str` lists no values, so the source test above misses
    # it, and the fields would still name it while silently widening to free text.
    for schemas in ("feedback", "unanswered"):
        tree = ast.parse(
            (FEATURES / schemas / "schemas.py").read_text(encoding="utf-8")
        )
        assert not [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Assign) and n.targets[0].id == "FeedbackReason"
        ]
