"""`plumbline-feedback-export`: a composition root, so it may read `Settings`."""

import argparse
from pathlib import Path

import psycopg
import yaml

from plumbline.core.settings import Settings
from plumbline.features.feedback import service

DEFAULT_OUT = Path(__file__).parents[5] / "evals" / "feedback" / "candidates.yaml"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="plumbline-feedback-export",
        description="Write recorded feedback as golden-set candidates for review.",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    with psycopg.connect(Settings.from_env().database_url, connect_timeout=5) as conn:
        candidates = service.export_candidates(conn)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        yaml.safe_dump(candidates, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    print(f"wrote {len(candidates)} candidates to {args.out}")
    return 0
