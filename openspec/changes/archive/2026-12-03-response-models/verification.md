## Checks Run

All run this session at commit bf868d2 (working tree clean except untracked `plan.md`).

| Command | Result |
| --- | --- |
| `uv run python -m pytest -q` (backend/) | 573 passed, 1 skipped, 0 failed; Postgres (local docker) was up, so `db` tests ran |
| `uv run ruff check .` (backend/) | All checks passed |
| `uv run ruff format --check .` (backend/) | 143 files already formatted |
| `mkdocs build --strict` | Built with no warnings |
| `openspec validate response-models` | Change is valid |
| `openspec validate --all` | 21 passed, 0 failed |
| Backend type check | Not run: none is configured (AGENTS.md lists ruff and pytest only) |
| Frontend `npm run lint && npm run build`, `npm test` | Not run: frontend untouched, bodies byte-identical |
| Drift check | Not applicable: no `db-change` label, no Alembic revision |

**`TurnCitation.locator: str` against the database:** the citation `locator` is copied from `chunks.locator` when the answer is saved (`graph.py`, since the first answering commit). That column is `text NOT NULL` in `backend/migrations/versions/0001_initial.py:48`. `answers.citations` is jsonb with no constraint of its own, but its only writer takes the value from the NOT NULL column. No change needed. UNVERIFIED: rows in a real database, since none was inspected; confirm with a count of `answers.citations` entries lacking `locator` if desired.

## Scenario Coverage

| Spec scenario | Test |
| --- | --- |
| N/A: no delta specs (`archived with --skip-specs`) | Criteria are covered by `tests/test_response_bytes.py` (26 byte cases), `test_openapi_contract.py::test_openapi_only_gained_response_models_since_109`, `::test_openapi_kept_every_schema_since_109`, `::test_every_json_success_response_names_a_model`, `::test_openapi_matches_fixture`, and `tests/test_core_types.py` |

## Eval Results

N/A per eval-plan (bodies byte-identical; retrieval, prompts and graph unchanged).

## Deviations

From design.md, all recorded in the change documents:
- Today's `-> dict` routes serialize through Pydantic (`Z`), not `jsonable_encoder` (`+00:00`). Raw datetimes stay plain `datetime`; `IsoDatetime` is used only for conversations' `updated_at`. Follow-up #130.
- `IsoDatetime` carries `WithJsonSchema` because the serialization-mode schema lost `format: date-time`.
- Byte test renders with `pydantic_core.to_json` and takes the expected dict from a spy on the service function.
- `openapi.json` was regenerated per group (2.1-2.3), not once; `openapi.before-109.json` comes from git at 341bfb3.
- Additions-only test strips 2xx `content` only; an extra test pins the old `components/schemas` (user decision).
- Closed sets are `str`, not `Literal`. Follow-up #131.

UNVERIFIED: byte cases contain no non-finite floats, control characters or `Decimal`; only a UTC database session timezone was tested.

## Verdict

PASS
