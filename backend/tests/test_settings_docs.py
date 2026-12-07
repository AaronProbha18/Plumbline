"""The user docs' Configuration table lists every setting the code reads, once each."""

import ast
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parents[2]
PAGE = ROOT / "docs/run/configuration.md"
NAME = re.compile(r"\b(?:PLUMBLINE_[A-Z0-9]+(?:_[A-Z0-9]+)*|DATABASE_URL)\b")
COMPOSE_VAR = re.compile(r"\$\{(POSTGRES_[A-Z]+)")
BACKTICKED = re.compile(r"`([A-Z][A-Z0-9_]*)`")


def _read_by_code() -> set[str]:
    """Names inside string literals in backend/src and backend/migrations."""
    names = set()
    for folder in ("src", "migrations"):
        for path in (ROOT / "backend" / folder).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    names.update(NAME.findall(node.value))
    return names


def _read_by_compose() -> set[str]:
    return set(COMPOSE_VAR.findall((ROOT / "docker-compose.yml").read_text("utf-8")))


def _listed_in_table() -> Counter:
    """Backticked names in the first cell of each table row."""
    listed = Counter()
    for line in PAGE.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            listed.update(BACKTICKED.findall(line.split("|")[1]))
    return listed


def test_configuration_table_lists_exactly_the_settings_in_use():
    expected = _read_by_code() | _read_by_compose()
    listed = _listed_in_table()

    assert expected, "found no settings; the collector is broken"
    assert sorted(expected - set(listed)) == [], "missing from the table"
    assert sorted(set(listed) - expected) == [], "in the table but not read"
    assert [n for n, count in listed.items() if count > 1] == [], "listed twice"
