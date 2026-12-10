"""Re-embed eval (change re-embed-documents, task 2.4).

Per connector, in a throwaway database: index the corpus with model A, switch to model B,
run the re_embed work until about half the documents are done, score the golden set
(mid-run), finish the re-embed, score it again (re-embedded). Scoring is the runner's own.
Direct-B baselines come from `plumbline-eval` itself, which indexes with the configured model.

    PLUMBLINE_EMBEDDINGS=<B> PLUMBLINE_LLM=... PLUMBLINE_JUDGE_LLM=... \\
      uv run python ../evals/re_embed_harness.py --model-a <A> --reports ../evals/reports/200

UNVERIFIED: not run end to end yet (needs the models; see eval-report.md).
"""

import argparse
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

from plumbline.answering.graph import build_graph
from plumbline.connectors.registry import load_connectors
from plumbline.core.retrieval import Scope
from plumbline.core.settings import Settings
from plumbline.evals.golden import load_golden
from plumbline.evals.runner import EVALS_DIR, _isolated_db, _sample
from plumbline.evals.scoring import aggregate, score_question
from plumbline.features.documents import service as documents
from plumbline.infra import models
from plumbline.infra.pgvector import PgVectorRetriever
from plumbline.ingest.pipeline import ingest


class _Halfway(Exception):
    pass


def _score(conn, items, graph, judge, stems, model):
    """Metrics, plus the two mid-run counters of eval-plan.md."""
    scores = [
        score_question(
            i, graph.invoke({"question": i.question, "scope": Scope()}), judge, stems
        )
        for i in items
    ]
    cited = {c["document_id"] for s in scores for c in s.citations}
    wrong = conn.execute(
        "SELECT count(*) FROM documents WHERE public_id = ANY(%s)"
        " AND embedding_model IS DISTINCT FROM %s",
        (list(cited), model),
    ).fetchone()[0]
    return {
        "metrics": aggregate(scores),
        "citations_from_other_model": wrong,
        "questions": [asdict(s) for s in scores],
    }


def _connector(name, connector, a, b, settings, llm, judge, sample, reports):
    items = _sample(
        load_golden(EVALS_DIR / "connectors" / name / "golden.yaml"), sample
    )
    corpus = EVALS_DIR / "connectors" / name / "corpus"
    emb_a = models.embeddings(replace(settings, embeddings=a))
    emb_b = models.embeddings(replace(settings, embeddings=b))
    with _isolated_db(name, settings.database_url) as conn:
        stems = {}
        for f in sorted(
            p
            for p in corpus.iterdir()
            if p.is_file() and p.suffix.lower() in connector.extensions
        ):
            stems[
                ingest(
                    conn, f.read_bytes(), f.name, {name: connector}, emb_a, a
                ).document_id
            ] = f.stem
        graph = build_graph(
            PgVectorRetriever(conn, emb_b, b), llm, settings.abstain_threshold
        )

        def stop_halfway(done, total):
            if total and done >= total // 2:
                raise _Halfway

        try:
            documents.re_embed(
                conn, {}, embeddings=emb_b, model=b, progress=stop_halfway
            )
        except _Halfway:
            pass
        mid = _score(conn, items, graph, judge, stems, b)
        # ponytail: unanswered entries for filter-caused abstentions are not checked here;
        # that path lives in chat.service.answer (unit tested). Add a real /chat pass if needed.
        documents.re_embed(
            conn, {}, embeddings=emb_b, model=b, progress=lambda d, t: None
        )
        done = _score(conn, items, graph, judge, stems, b)
    for label, result in (("mid-run", mid), ("re-embedded", done)):
        path = Path(f"{reports}-{name}-{label}.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        print(
            name,
            label,
            result["metrics"],
            "other-model citations:",
            result["citations_from_other_model"],
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-a", required=True, help="provider:model indexed first")
    parser.add_argument(
        "--reports", type=Path, required=True, help="report path prefix"
    )
    parser.add_argument("--connectors")
    parser.add_argument("--sample", type=int)
    args = parser.parse_args()
    settings = Settings.from_env()
    if not (settings.embeddings and settings.llm and settings.judge_llm):
        print(
            "NO RESULT: set PLUMBLINE_EMBEDDINGS (model B), PLUMBLINE_LLM, PLUMBLINE_JUDGE_LLM",
            file=sys.stderr,
        )
        return 2
    llm, judge = models.chat_model(settings), models.judge_model(settings)
    available = {
        n: c
        for n, c in load_connectors().items()
        if (EVALS_DIR / "connectors" / n / "golden.yaml").exists()
    }
    for name in args.connectors.split(",") if args.connectors else available:
        _connector(
            name,
            available[name],
            args.model_a,
            settings.embeddings,
            settings,
            llm,
            judge,
            args.sample,
            args.reports,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
