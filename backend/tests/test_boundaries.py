"""Enforce the boundary rules in docs/architecture/overview.md."""

import ast
import re
from pathlib import Path

BACKEND = Path(__file__).parents[1]
PKG = BACKEND / "src" / "plumbline"


def _imports(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_graph_knows_nothing_about_http_or_db():
    imports = _imports(PKG / "graph.py")

    assert not {m for m in imports if m.split(".")[0] in {"psycopg", "fastapi"}}


def test_builtin_connectors_use_only_the_public_contract():
    for path in (PKG / "connectors" / "builtin").glob("*.py"):
        internal = {m for m in _imports(path) if m.startswith("plumbline")}
        assert internal <= {"plumbline.connectors.contract"}, path.name


def _reads_environment(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "os"
            and node.attr in {"environ", "getenv"}
        ):
            return True
        if (
            isinstance(node, ast.ImportFrom)
            and node.module == "os"
            and {a.name for a in node.names} & {"environ", "getenv"}
        ):
            return True
    return False


def test_only_core_settings_reads_the_environment():
    readers = {
        p.relative_to(PKG).as_posix()
        for p in PKG.rglob("*.py")
        if _reads_environment(ast.parse(p.read_text(encoding="utf-8")))
    }

    assert readers == {"core/settings.py"}, readers


def test_core_imports_no_io_or_other_plumbline_package():
    for path in (PKG / "core").glob("*.py"):
        for module in _imports(path):
            root = module.split(".")[0]
            assert root not in {"psycopg", "fastapi", "httpx"}, path.name
            assert root != "plumbline" or module.startswith("plumbline.core"), path.name


_CORE_ERRORS = {"PlumblineError", "NotFound", "Conflict", "InvalidInput", "Unsupported"}


def test_app_maps_no_core_error_by_hand():
    mapped = {"ParseError"}
    for path in PKG.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ClassDef) and any(
                getattr(b, "id", "") in mapped | _CORE_ERRORS for b in node.bases
            ):
                mapped.add(node.name)
    mapped |= _CORE_ERRORS
    files = [PKG / "api" / "app.py", *PKG.glob("features/*/routes.py")]
    assert len(files) > 1, "no routes files found"
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for fn in tree.body:
            if isinstance(fn, ast.FunctionDef) and fn.name != "index_samples":
                for node in ast.walk(fn):
                    if isinstance(node, ast.ExceptHandler) and node.type:
                        named = {
                            getattr(n, "id", getattr(n, "attr", ""))
                            for n in ast.walk(node.type)
                        }
                        assert not named & mapped, f"{path.name}: {fn.name}"


# Routes may import fastapi, their own service and schemas, and api.deps (ADR 0005).
# Until a feature's service exists, its routes call the flat module below; each entry
# names the issue that removes it. The check fails on a stale entry or a missing "#N".
LEGACY_ROUTE_IMPORTS = {
    "features/chat/routes.py": {("plumbline.graph", "#98")},
    "features/collections/routes.py": {("plumbline.collections", "#92")},
    "features/conversations/routes.py": {("plumbline.conversations", "#93")},
    "features/documents/routes.py": {
        ("plumbline.collections", "#96"),
        ("plumbline.connectors", "#96"),
        ("plumbline.ingestion", "#96"),
    },
    "features/feedback/routes.py": {("plumbline.feedback", "#95")},
    "features/quality/routes.py": {
        ("plumbline.connectors", "#97"),
        ("plumbline.quality", "#97"),
    },
    "features/system/routes.py": {("plumbline.model_status", "#102")},
    "features/unanswered/routes.py": {("plumbline.unanswered", "#94")},
}


def _internal_imports(path: Path) -> set[str]:
    """Dotted plumbline modules (and psycopg) a file imports, `from plumbline import x` as plumbline.x."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "plumbline":
                names.update(f"plumbline.{a.name}" for a in node.names)
            else:
                names.add(node.module)
    return {n for n in names if n.split(".")[0] in {"plumbline", "psycopg"}}


def _route_files():
    return {p.relative_to(PKG).as_posix(): p for p in PKG.glob("features/*/routes.py")}


def test_routes_import_only_what_adr_0005_allows():
    for rel, path in _route_files().items():
        feature = rel.split("/")[1]
        allowed = {f"plumbline.features.{feature}.{m}" for m in ("service", "schemas")}
        allowed.add("plumbline.api.deps")
        legacy = {m for m, _ in LEGACY_ROUTE_IMPORTS.get(rel, set())}
        unlisted = _internal_imports(path) - allowed - legacy
        assert not unlisted, f"{rel} imports {sorted(unlisted)}"


def test_legacy_route_imports_have_no_stale_entry():
    files = _route_files()
    for rel, entries in LEGACY_ROUTE_IMPORTS.items():
        assert rel in files, f"{rel} does not exist"
        stale = {m for m, _ in entries} - _internal_imports(files[rel])
        assert not stale, f"{rel} no longer imports {sorted(stale)}"


def test_legacy_route_imports_name_an_issue():
    for rel, entries in LEGACY_ROUTE_IMPORTS.items():
        for module, issue in entries:
            assert re.fullmatch(r"#\d+", issue), f"{rel}: {module} has no #<number>"


def test_app_py_defines_no_route_handler():
    tree = ast.parse((PKG / "api" / "app.py").read_text(encoding="utf-8"))
    decorated = {
        n.name
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.decorator_list
    }
    # `spa` is the UI fallback, not a feature route.
    assert decorated <= {"spa"}, decorated
