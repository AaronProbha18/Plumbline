"""Enforce the boundary rules in docs/architecture/overview.md."""

import ast
import re
import sys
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
        internal = {m for m in _imports(path) if _in(m, "plumbline")}
        assert internal <= {"plumbline.connectors.contract"}, path.name


def test_only_core_settings_reads_the_environment():
    readers = {
        p.relative_to(PKG).as_posix()
        for p in PKG.rglob("*.py")
        if "os.environ" in p.read_text(encoding="utf-8")
        or "os.getenv" in p.read_text(encoding="utf-8")
    }

    assert readers == {"core/settings.py"}, readers


def test_core_imports_no_io_or_other_plumbline_package():
    for path in (PKG / "core").glob("*.py"):
        for module in _imports(path):
            root = module.split(".")[0]
            assert root not in {"psycopg", "fastapi", "httpx"}, path.name
            assert root != "plumbline" or _in(module, "plumbline.core"), path.name


_CORE_ERRORS = {
    "PlumblineError",
    "NotFound",
    "Conflict",
    "InvalidInput",
    "Unsupported",
    "Unavailable",
}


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
            if isinstance(fn, ast.FunctionDef):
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
    "features/system/routes.py": {("plumbline.model_status", "#102")},
}


def _internal_imports(path: Path) -> set[str]:
    """Dotted plumbline modules (and psycopg) a file imports, `from plumbline import x` as plumbline.x (same for a feature package)."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "plumbline" or re.fullmatch(
                r"plumbline\.features\.\w+", node.module
            ):
                names.update(f"{node.module}.{a.name}" for a in node.names)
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


# Per-file rules of ADR 0005 for features that have their service layer.
# Each migration PR adds its feature here.
FEATURE_PACKAGES = [
    "collections",
    "conversations",
    "feedback",
    "unanswered",
    "documents",
    "quality",
    "chat",
    "jobs",
    "starter_questions",
]


# A service may import its own repo, other features' services, answering, ingest and
# core (ADR 0005). Until a dependency is behind a service, each entry below names the
# issue that removes it. The check fails on a stale entry or a missing "#N".
LEGACY_SERVICE_IMPORTS = {
    "features/documents/service.py": {
        ("plumbline.ingestion", "#99"),
        ("plumbline.connectors", "#99"),
    },
    "features/chat/service.py": {("plumbline.graph", "#99")},
    "features/unanswered/service.py": {("plumbline.graph", "#99")},
}


def _feature_file(feature: str, name: str) -> Path:
    return PKG / "features" / feature / f"{name}.py"


def _in(module: str, *packages: str) -> bool:
    """Whole-package match: `plumbline.ingest` is not `plumbline.ingestion`."""
    return any(module == p or module.startswith(p + ".") for p in packages)


def _plumbline_imports(path: Path) -> set[str]:
    return {m for m in _internal_imports(path) if _in(m, "plumbline")}


def test_feature_service_imports_no_http_api_or_infra():
    for feature in FEATURE_PACKAGES:
        path = _feature_file(feature, "service")
        forbidden = {
            m
            for m in _internal_imports(path) | _imports(path)
            if m.split(".")[0] == "fastapi"
            or _in(m, "plumbline.api", "plumbline.infra")
        }
        assert not forbidden, f"{feature}/service.py imports {sorted(forbidden)}"


def test_feature_service_imports_only_what_adr_0005_allows():
    for feature in FEATURE_PACKAGES:
        rel = f"features/{feature}/service.py"
        legacy = {m for m, _ in LEGACY_SERVICE_IMPORTS.get(rel, set())}
        unlisted = {
            m
            for m in _internal_imports(_feature_file(feature, "service"))
            if not (
                m.split(".")[0] == "psycopg"
                or _in(m, "plumbline.core", "plumbline.answering", "plumbline.ingest")
                or m == f"plumbline.features.{feature}.repo"
                or m == f"plumbline.features.{feature}.schemas"
                or re.fullmatch(r"plumbline\.features\.\w+\.service", m)
                or m in legacy
            )
        }
        assert not unlisted, f"{rel} imports {sorted(unlisted)}"


def test_legacy_service_imports_have_no_stale_entry():
    for rel, entries in LEGACY_SERVICE_IMPORTS.items():
        path = PKG / rel
        assert path.exists(), f"{rel} does not exist"
        stale = {m for m, _ in entries} - _internal_imports(path)
        assert not stale, f"{rel} no longer imports {sorted(stale)}"


def test_legacy_service_imports_name_an_issue():
    for rel, entries in LEGACY_SERVICE_IMPORTS.items():
        for module, issue in entries:
            assert re.fullmatch(r"#\d+", issue), f"{rel}: {module} has no #<number>"


def test_no_feature_file_imports_infra():
    files = list(PKG.glob("features/*/*.py"))
    assert len(files) > 1, "no feature files found"
    for path in files:
        forbidden = {
            m
            for m in _internal_imports(path) | _imports(path)
            if _in(m, "plumbline.infra")
        }
        assert not forbidden, (
            f"{path.relative_to(PKG).as_posix()} imports {sorted(forbidden)}"
        )


def test_feature_repo_imports_only_psycopg_and_core():
    for feature in FEATURE_PACKAGES:
        path = _feature_file(feature, "repo")
        if not path.exists():
            continue
        extra = {m for m in _plumbline_imports(path) if not _in(m, "plumbline.core")}
        assert not extra, f"{feature}/repo.py imports {sorted(extra)}"


def test_feature_without_repo_imports_no_psycopg_in_service():
    for feature in FEATURE_PACKAGES:
        if _feature_file(feature, "repo").exists():
            continue
        path = _feature_file(feature, "service")
        sql = {m for m in _internal_imports(path) if _in(m, "psycopg")}
        assert not sql, f"{feature}/service.py imports {sorted(sql)}"


def test_feature_schemas_import_no_sql_or_repo():
    for feature in FEATURE_PACKAGES:
        path = _feature_file(feature, "schemas")
        bad = {
            m
            for m in _internal_imports(path)
            if m.split(".")[0] == "psycopg" or m.endswith(".repo")
        }
        assert not bad, f"{feature}/schemas.py imports {sorted(bad)}"


def test_no_feature_imports_another_features_repo():
    for path in PKG.glob("features/*/*.py"):
        own = path.parent.name
        for module in _internal_imports(path):
            parts = module.split(".")
            if parts[:2] == ["plumbline", "features"] and len(parts) >= 4:
                assert not (parts[3] == "repo" and parts[2] != own), (
                    f"{path.relative_to(PKG).as_posix()} imports {module}"
                )


def test_feature_schemas_import_only_pydantic_stdlib_and_core():
    for path in PKG.glob("features/*/schemas.py"):
        for module in _imports(path):
            top = module.split(".")[0]
            assert (
                top == "pydantic"
                or top in sys.stdlib_module_names
                or _in(module, "plumbline.core")
            ), f"{path.relative_to(PKG).as_posix()} imports {module}"
