"""Each boundary rule fails, with the expected message, on a deliberate bad edit.

Every case edits one file in a session-wide copy of the package (never `src/`),
points `test_boundaries.PKG` at the copy, and expects the named test to fail.
"""

import contextlib
import shutil

import pytest
import test_boundaries as tb

REAL_PKG = tb.PKG  # the pristine source: read only, never written, never patched
_NOT_FOUND = (
    "\n\ndef _x():\n    try:\n        pass\n    except NotFound:\n        pass\n"
)
_STALE = {"features/collections/service.py": {("plumbline.graph", "#1")}}
_NO_ISSUE = {"features/collections/service.py": {("plumbline.answering", "")}}
_STALE_ROUTE = {"features/system/routes.py": {("plumbline.model_status", "#1")}}

# (id, file edited, (old, new) with old None = append, patches on test_boundaries,
#  boundary test, message substring)
CASES = [
    (
        "routes-psycopg",
        "features/documents/routes.py",
        (None, "\nimport psycopg\n"),
        {},
        "test_routes_import_only_what_adr_0005_allows",
        "features/documents/routes.py imports ['psycopg']",
    ),
    (
        "routes-own-repo",
        "features/documents/routes.py",
        (None, "\nimport plumbline.features.documents.repo\n"),
        {},
        "test_routes_import_only_what_adr_0005_allows",
        "imports ['plumbline.features.documents.repo']",
    ),
    (
        "routes-connectors",
        "features/documents/routes.py",
        (None, "\nimport plumbline.connectors\n"),
        {},
        "test_routes_import_only_what_adr_0005_allows",
        "imports ['plumbline.connectors']",
    ),
    (
        "routes-catches-core-error",
        "features/collections/routes.py",
        (None, _NOT_FOUND),
        {},
        "test_app_maps_no_core_error_by_hand",
        "routes.py: _x",
    ),
    (
        "service-fastapi",
        "features/collections/service.py",
        (None, "\nimport fastapi\n"),
        {},
        "test_feature_service_imports_no_http_api_or_infra",
        "collections/service.py imports ['fastapi']",
    ),
    (
        "service-api-deps",
        "features/collections/service.py",
        (None, "\nimport plumbline.api.deps\n"),
        {},
        "test_feature_service_imports_no_http_api_or_infra",
        "imports ['plumbline.api.deps']",
    ),
    (
        "service-sibling-prefix",
        "features/collections/service.py",
        (None, "\nimport plumbline.ingestionx\n"),
        {},
        "test_feature_service_imports_only_what_adr_0005_allows",
        "imports ['plumbline.ingestionx']",
    ),
    (
        "service-unlisted-connectors",
        "features/collections/service.py",
        (None, "\nimport plumbline.connectors\n"),
        {},
        "test_feature_service_imports_only_what_adr_0005_allows",
        "imports ['plumbline.connectors']",
    ),
    (
        # plumbline.models is illustrative: the test only parses the import, so the
        # module need not exist. Do not retarget it.
        "service-unlisted-flat-module",
        "features/collections/service.py",
        (None, "\nimport plumbline.models\n"),
        {},
        "test_feature_service_imports_only_what_adr_0005_allows",
        "imports ['plumbline.models']",
    ),
    (
        "service-stale-entry",
        None,
        None,
        {"LEGACY_SERVICE_IMPORTS": _STALE},
        "test_legacy_service_imports_have_no_stale_entry",
        "no longer imports ['plumbline.graph']",
    ),
    (
        "service-entry-without-issue",
        None,
        None,
        {"LEGACY_SERVICE_IMPORTS": _NO_ISSUE},
        "test_legacy_service_imports_name_an_issue",
        "plumbline.answering has no #<number>",
    ),
    (
        "repo-imports-ingest",
        "features/collections/repo.py",
        (None, "\nimport plumbline.ingest\n"),
        {},
        "test_feature_repo_imports_only_psycopg_and_core",
        "repo.py imports ['plumbline.ingest']",
    ),
    (
        "schemas-psycopg",
        "features/collections/schemas.py",
        (None, "\nimport psycopg\n"),
        {},
        "test_feature_schemas_import_no_sql_or_repo",
        "schemas.py imports ['psycopg']",
    ),
    (
        "other-feature-repo",
        "features/collections/service.py",
        (None, "\nimport plumbline.features.documents.repo\n"),
        {},
        "test_no_feature_imports_another_features_repo",
        "imports plumbline.features.documents.repo",
    ),
    (
        "route-entry-stale",
        None,
        None,
        {"LEGACY_ROUTE_IMPORTS": _STALE_ROUTE},
        "test_legacy_route_imports_have_no_stale_entry",
        "no longer imports ['plumbline.model_status']",
    ),
    (
        "route-entry-without-issue",
        None,
        None,
        {
            "LEGACY_ROUTE_IMPORTS": {
                "features/system/routes.py": {("plumbline.model_status", "")}
            }
        },
        "test_legacy_route_imports_name_an_issue",
        "plumbline.model_status has no #<number>",
    ),
    (
        "core-imports-other-package",
        "core/ids.py",
        (None, "\nimport plumbline.ingest\n"),
        {},
        "test_core_imports_no_io_or_other_plumbline_package",
        "core/ids.py imports plumbline.ingest",
    ),
    (
        "ingest-imports-answering",
        "ingest/chunking.py",
        (None, "\nimport plumbline.answering\n"),
        {},
        "test_ingest_imports_only_core_and_connectors",
        "ingest/chunking.py imports ['plumbline.answering']",
    ),
    (
        "answering-imports-ingest",
        "answering/prompts.py",
        (None, "\nimport plumbline.ingest\n"),
        {},
        "test_answering_imports_only_core",
        "answering/prompts.py imports ['plumbline.ingest']",
    ),
    (
        "infra-imports-ingest",
        "infra/jobs.py",
        (None, "\nimport plumbline.ingest\n"),
        {},
        "test_infra_imports_only_core",
        "infra/jobs.py imports ['plumbline.ingest']",
    ),
    (
        "feature-file-imports-connectors",
        "features/collections/schemas.py",
        (None, "\nimport plumbline.connectors\n"),
        {},
        "test_feature_files_import_only_their_layer_neighbours",
        "features/collections/schemas.py imports ['plumbline.connectors']",
    ),
    (
        "feature-cli-imports-connectors",
        "features/feedback/cli.py",
        (None, "\nimport plumbline.connectors\n"),
        {},
        "test_feature_cli_may_also_import_infra",
        "features/feedback/cli.py imports ['plumbline.connectors']",
    ),
    (
        "service-imports-infra",
        "features/collections/service.py",
        (None, "\nimport plumbline.infra\n"),
        {},
        "test_no_feature_file_imports_infra",
        "features/collections/service.py imports ['plumbline.infra']",
    ),
    (
        "non-root-imports-infra",
        "connectors/contract.py",
        (None, "\nimport plumbline.infra\n"),
        {},
        "test_only_composition_roots_import_infra",
        "connectors/contract.py imports ['plumbline.infra']",
    ),
    (
        "stray-root-file",
        "stray.py",
        (None, "x = 1\n"),
        {},
        "test_package_root_holds_only_init_py",
        "['stray.py']",
    ),
    (
        "stray-root-package",
        "utils/__init__.py",
        (None, "x = 1\n"),
        {},
        "test_package_root_directories_are_the_adr_0005_set",
        "unexpected ['utils']",
    ),
    (
        "litellm-outside-models",
        "features/documents/routes.py",
        (None, "\nimport litellm\n"),
        {},
        "test_only_infra_models_imports_litellm",
        "features/documents/routes.py imports ['litellm']",
    ),
    (
        "litellm-submodule-outside-models",
        "infra/pgvector.py",
        (None, "\nfrom litellm.types import utils\n"),
        {},
        "test_only_infra_models_imports_litellm",
        "infra/pgvector.py imports ['litellm.types'",
    ),
    (
        "langchain-chat-models",
        "answering/graph.py",
        (None, "\nfrom langchain.chat_models import init_chat_model\n"),
        {},
        "test_nothing_imports_langchain_model_initialisers_or_langchain_ollama",
        "answering/graph.py imports ['langchain.chat_models'",
    ),
    (
        "langchain-embeddings-by-name",
        "infra/models.py",
        (None, "\nfrom langchain import embeddings\n"),
        {},
        "test_nothing_imports_langchain_model_initialisers_or_langchain_ollama",
        "infra/models.py imports ['langchain.embeddings']",
    ),
    (
        "langchain-ollama",
        "infra/models.py",
        (None, "\nimport langchain_ollama\n"),
        {},
        "test_nothing_imports_langchain_model_initialisers_or_langchain_ollama",
        "imports ['langchain_ollama']",
    ),
]


@pytest.fixture(scope="session")
def pkg_copy(tmp_path_factory):
    dest = tmp_path_factory.mktemp("pkg") / "plumbline"
    shutil.copytree(tb.PKG, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


@contextlib.contextmanager
def _edited(pkg_copy, monkeypatch, rel, edit, patches):
    """Apply one bad edit to the shared copy, point `tb.PKG` at it, restore on exit."""
    real = REAL_PKG
    monkeypatch.setattr(tb, "PKG", pkg_copy)
    for name, value in patches.items():
        monkeypatch.setattr(tb, name, value)
    path = pkg_copy / rel if rel else None
    try:
        if edit:
            old, new = edit
            before = (
                (real / rel).read_text(encoding="utf-8")
                if (real / rel).exists()
                else ""
            )
            if old is None:
                after = before + new
            else:
                assert old in before, f"edit target not found in {rel}"
                after = before.replace(old, new, 1)
            assert after != before, "the edit changed nothing"
            path.parent.mkdir(exist_ok=True)
            path.write_text(after, encoding="utf-8")
        yield
    finally:
        if path is not None:
            if (real / rel).exists():
                shutil.copyfile(real / rel, path)
            else:
                path.unlink(missing_ok=True)
                if not (real / rel).parent.exists():
                    path.parent.rmdir()  # a stray package directory the edit created


@pytest.mark.parametrize(
    ("rel", "edit", "patches", "test", "message"),
    [c[1:] for c in CASES],
    ids=[c[0] for c in CASES],
)
def test_bad_edit_fails_the_named_boundary_test(
    pkg_copy, monkeypatch, rel, edit, patches, test, message
):
    with _edited(pkg_copy, monkeypatch, rel, edit, patches):
        with pytest.raises(AssertionError) as exc:
            getattr(tb, test)()
        assert message in str(exc.value)


def test_infra_import_is_allowed_in_cli_but_not_in_a_service(pkg_copy, monkeypatch):
    bad = (None, "\nimport plumbline.infra\n")
    with _edited(pkg_copy, monkeypatch, "features/feedback/cli.py", bad, {}):
        tb.test_no_feature_file_imports_infra()
        tb.test_feature_cli_may_also_import_infra()
        tb.test_only_composition_roots_import_infra()
    with _edited(pkg_copy, monkeypatch, "features/collections/service.py", bad, {}):
        with pytest.raises(AssertionError, match="collections/service.py imports"):
            tb.test_no_feature_file_imports_infra()
        with pytest.raises(AssertionError, match="collections/service.py imports"):
            tb.test_only_composition_roots_import_infra()
