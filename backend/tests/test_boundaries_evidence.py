"""Each boundary rule fails, with the expected message, on a deliberate bad edit.

Every case edits one file in a session-wide copy of the package (never `src/`),
points `test_boundaries.PKG` at the copy, and expects the named test to fail.
"""

import shutil

import pytest
import test_boundaries as tb

_NOT_FOUND = (
    "\n\ndef _x():\n    try:\n        pass\n    except NotFound:\n        pass\n"
)
_STALE = {"features/collections/service.py": {("plumbline.graph", "#1")}}
_NO_ISSUE = {"features/collections/service.py": {("plumbline.answering", "")}}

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
        "features/system/routes.py",
        ("from plumbline import model_status\n", ""),
        {},
        "test_legacy_route_imports_have_no_stale_entry",
        "no longer imports ['plumbline.model_status']",
    ),
    (
        "route-entry-removed",
        None,
        None,
        {"LEGACY_ROUTE_IMPORTS": {}},
        "test_routes_import_only_what_adr_0005_allows",
        "imports ['plumbline.model_status']",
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
        "ids.py",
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
        "test_package_root_holds_only_allowlisted_modules",
        "['stray.py']",
    ),
]


@pytest.fixture(scope="session")
def pkg_copy(tmp_path_factory):
    dest = tmp_path_factory.mktemp("pkg") / "plumbline"
    shutil.copytree(tb.PKG, dest, ignore=shutil.ignore_patterns("__pycache__"))
    return dest


@pytest.mark.parametrize(
    ("rel", "edit", "patches", "test", "message"),
    [c[1:] for c in CASES],
    ids=[c[0] for c in CASES],
)
def test_bad_edit_fails_the_named_boundary_test(
    pkg_copy, monkeypatch, rel, edit, patches, test, message
):
    real = tb.PKG  # read before patching: the pristine source, never written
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
            path.write_text(after, encoding="utf-8")
        with pytest.raises(AssertionError) as exc:
            getattr(tb, test)()
        assert message in str(exc.value)
    finally:
        if path is not None:
            if (real / rel).exists():
                shutil.copyfile(real / rel, path)
            else:
                path.unlink(missing_ok=True)
