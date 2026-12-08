"""Dump or compare retrieval results, to show a refactor retrieves identically.

Run from `backend/` (it imports `plumbline`), against the local dev database
(`DATABASE_URL`) with the samples indexed, at least one collection, and the
embedding model up (`PLUMBLINE_EMBEDDINGS`). The same db, documents and models
must be used for both runs.

    # on the pre-move tree (main)
    uv run python ../scripts/retrieval_parity.py --out ../.parity/main.jsonl
    # on the branch, after the Retriever protocol lands
    uv run python ../scripts/retrieval_parity.py --out ../.parity/branch.jsonl
    # exit 0: same chunk ids and ranks, scores within 1e-6
    uv run python ../scripts/retrieval_parity.py --compare ../.parity/main.jsonl ../.parity/branch.jsonl

The dump asks every eval question unscoped and with the lowest collection id as
scope. It is read-only. `.parity/` is gitignored; never commit a dump.
"""

import argparse
import json
import sys
from pathlib import Path

import psycopg

from plumbline import models
from plumbline.core.settings import Settings
from plumbline.evals.golden import load_golden
from plumbline.evals.runner import EVALS_DIR
from plumbline.retrieval import DEFAULT_TOP_K, retrieve

TOLERANCE = 1e-6
KEY = ("question", "scope", "rank", "chunk_id")


def dump(out: Path) -> int:
    settings = Settings.from_env()
    questions = [
        item.question
        for path in sorted(EVALS_DIR.glob("connectors/*/golden.yaml"))
        for item in load_golden(path)
    ]
    embeddings = models.embeddings(settings)
    out.parent.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        row = conn.execute(
            "SELECT id, public_id FROM collections ORDER BY id LIMIT 1"
        ).fetchone()
        if row is None:
            print("no collection in the database; create one in the app first", file=sys.stderr)
            return 1
        collection_id, public_id = row
        scopes = (("all", None), (public_id, [collection_id]))
        with out.open("w", encoding="utf-8") as f:
            for question in questions:
                for scope, ids in scopes:
                    chunks = retrieve(
                        conn, embeddings, question, DEFAULT_TOP_K, collection_ids=ids
                    )
                    for rank, c in enumerate(chunks, 1):
                        f.write(
                            json.dumps(
                                {
                                    "question": question,
                                    "scope": scope,
                                    "rank": rank,
                                    "chunk_id": c.chunk_id,
                                    "score": c.score,
                                }
                            )
                            + "\n"
                        )
    print(f"wrote {out}")
    return 0


def compare(a: Path, b: Path) -> int:
    rows_a = [json.loads(line) for line in a.read_text(encoding="utf-8").splitlines()]
    rows_b = [json.loads(line) for line in b.read_text(encoding="utf-8").splitlines()]
    for i in range(max(len(rows_a), len(rows_b))):
        ra = rows_a[i] if i < len(rows_a) else None
        rb = rows_b[i] if i < len(rows_b) else None
        if (
            ra is None
            or rb is None
            or [ra[k] for k in KEY] != [rb[k] for k in KEY]
            or abs(ra["score"] - rb["score"]) > TOLERANCE
        ):
            print(f"first difference at row {i + 1}:\n  A: {ra}\n  B: {rb}")
            return 1
    print(f"identical: {len(rows_a)} rows")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="write a dump here")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("A", "B"))
    args = parser.parse_args()
    if args.compare:
        return compare(*args.compare)
    if args.out:
        return dump(args.out)
    parser.error("give --out PATH or --compare A B")


if __name__ == "__main__":
    sys.exit(main())
