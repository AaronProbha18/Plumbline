# ADR 0005: Backend feature packages and layers

## Status

Accepted.
Amended: #95: record_answer opens no transaction.
Amended: 2026-12: `api/deps.py` added as a composition root; it builds the per-request retriever (#99).
Amended: 2026-12: `models.py` and `model_status.py` moved into `infra/`, and `db.py` was removed, so the package root holds only the layers, `evals/` and `connectors/`; `api/deps.py` gains `get_chat_status` because routes may not import `infra` (#182).
Architecture and technical sign-off: business tech review.
Issue #87.

## Context

The backend is a flat package of about 28 modules. As features land, the
same strains repeat:

- `api/app.py` holds every route, the model caches and the SSE helpers, so
  each new feature adds routes to the same file.
- `new_public_id` lives in `ingestion.py` and is imported by unrelated
  features, and features call each other's internals, so the dependency
  graph has no direction.
- Each module mixes validation, rules and raw SQL, so logic can only be
  tested against Postgres.
- Each module defines its own errors and each route maps them by hand, so
  status codes drift.
- Environment variables are read in several modules.

The decision outlives the refactor that applies it. Background, with the
migration plan: the design doc "Plumbline Backend LLD: Package Structure
for Scale" (outside the repo, so this ADR states every rule in full).

## Decision

**Layers.** Each layer may import only the layers below it.

| Layer | Holds | May import |
| --- | --- | --- |
| `core/` | settings, errors, ids, protocols (`Retriever`, `ChatModel`, `Embedder`, `JobRunner`, `Scope`). No I/O. | nothing else from `plumbline` |
| `ingest/` | chunking, the ingestion pipeline | `core`, `connectors` |
| `answering/` | graph, prompts, retrieval types. No HTTP, no SQL. | `core` |
| `features/<name>/` | one package per feature | `core`, `ingest`, `answering`, other features' `service` |
| `api/` | `create_app`, `deps.py`, the error map | everything above |
| `infra/` | database, model factories, the pgvector retriever, job runner. Implements interfaces declared in `core`. | `core` |

Only the composition roots (`api/app.py`, `evals/runner.py` and a feature's
`features/<name>/cli.py`) import `infra/`. `connectors/` keeps its public
contract (ADR 0001) and is not a layer.

**Feature files.** Every feature package has `routes.py`, `service.py` and
`schemas.py`, plus `repo.py` when it has SQL.

| File | Holds | May import | Must not import |
| --- | --- | --- | --- |
| `routes.py` | an `APIRouter`; validates input, calls the service, returns schemas | `fastapi`, its own `service` and `schemas`, `api.deps` | `psycopg`, any `repo.py` |
| `service.py` | the rules; owns transactions; raises `core.errors` | its own `repo` and `schemas`, other features' `service`, `answering`, `ingest`, `core`, `psycopg` (type hints only) | `fastapi`, `api`, `infra` |
| `repo.py` | plain SQL, one function per query; takes a connection; returns dataclasses with internal ids | `psycopg`, `core` | anything else in `plumbline` |
| `schemas.py` | Pydantic request and response models, public ids only | `pydantic`, `core` | `psycopg`, `repo` |

A feature repo may read another feature's tables in read-only joins but never
writes them (`unanswered/repo.py` reads `answers`, `feedback` and `documents`).
A feature never imports another feature's `repo.py`. When it needs another
feature, it calls that feature's service.

**Anatomy of a feature package.** The first feature package,
`features/collections/`, sets the pattern the others follow.

- `routes.py` has one function per route. It calls the service and returns
  its result. It has no `try`/`except` and raises no `HTTPException`; a
  missing row is a `NotFound` raised by the service.
- `service.py` holds the rules and owns the errors the feature adds
  (`InvalidName(InvalidInput, ValueError)`, `DuplicateName(Conflict,
  ValueError)`). It calls the repo as `repo.<function>(conn, ...)` through
  the module, never `from repo import f`, so a test can replace the module.
- `repo.py` is one function per query, taking a connection and returning
  frozen dataclasses (internal id included) or plain values. It has no rules
  beyond translating a database error.
- `schemas.py` holds the request and response models.
  Sets shared across features live in `core`.
- A feature with no SQL has no `repo.py`; file reads at a trust boundary stay
  in the service (`features/quality/` reads the eval summary file). Such a
  service imports no `psycopg` at all, not even for type hints;
  `test_boundaries.py` enforces it.

*`DuplicateKey`.* A repo defines `class DuplicateKey(Exception)` and catches
`psycopg.errors.UniqueViolation` in the functions that can hit a unique
index. If `exc.diag.constraint_name` is the feature's own index (for
collections, `collections_name_lower`), it raises `DuplicateKey from exc`;
any other unique violation propagates unchanged, so an unrelated constraint
is never reported as a duplicate name. The service catches `DuplicateKey` and
raises the `Conflict` subtype. An update that matches no row also yields
nothing, so a `None` return cannot signal a duplicate.

*Tests.* The repo's SQL is covered by the Postgres-backed API tests. The
service is covered without Postgres by replacing its module attribute:
`monkeypatch.setattr(service, "repo", FakeRepo())` with a dummy connection.
The fake only checks the service's rules.

*Autocommit.* Connections are autocommit, so each statement commits alone.
`features/conversations/service.py` `record_turn` is the first service to open
`conn.transaction()`: it creates or resolves the conversation, calls
`feedback.record_answer` and touches the conversation in one transaction, with
no database error caught inside it. A caught `UniqueViolation` aborts the
surrounding transaction, so a service that must catch one uses a savepoint or
checks before inserting. `record_answer` opens no transaction: the caller owns
it, so its insert joins `record_turn`'s instead of nesting a savepoint.
`save_feedback` opens its own, since it is called directly by a route.

**Chat and conversations.** `features/conversations/` owns the `conversations`
table and the write of a turn (`record_turn`, with a thin `Recorder` that binds
the connection and model ids). `features/chat/` runs the graph and returns the
SSE stream's events. Chat records turns only through the conversations service's `Recorder`,
which `api/deps` builds and passes in. The chat service imports no
conversations module, and never its repo
(`test_no_feature_imports_another_features_repo`).
Values reach the service as arguments (`chat_model`, `embedding_model`,
`threshold`), not as `Settings`. Chat's check for an unknown `conversation_id`
raises `NotFound` in `features/chat/service.py`, and `record_turn` raises it too.
If chat ever streams tokens as they are generated (a generator, not a list), that
`NotFound` must still be raised before the first event, or an unknown
conversation becomes a 200 with a broken stream.

**Errors are raised by services and mapped once.** Services raise
`core.errors` types (`NotFound`, `Conflict`, `InvalidInput`, `Unsupported`,
`Unavailable`) and never status codes. One handler table in `api/errors.py` maps them to
responses (`Unavailable` is 503: a dependency outside the app failed). Routes
carry no `try`/`except` for domain errors.

**Settings are read once.** `core/settings.py` is the only reader of
environment variables, apart from the migration environment. The
composition roots build one settings object and pass it down.

**Does not change:**

- the connector contract and plug-in registry (ADR 0001)
- plain SQL through Alembic, no ORM
- sync routes in a threadpool
- the composition roots (`api/app.py`, `evals/runner.py` and a feature's `cli.py`)
- `evals/` exercising production code
- public `prefix_ULID` ids outward, the internal integer id never leaves
  the backend
- the `/chat` wire format and events

**Enforcement.** `tests/test_boundaries.py` (or `import-linter`) checks
the import tables above. Each migration PR updates it for the rules it
introduces. A service may import only its own repo and schemas, other features' services,
`answering`, `ingest`, `core` and `psycopg`; a flat module it still needs is
listed in `LEGACY_SERVICE_IMPORTS` in `tests/test_boundaries.py` (empty
today), beside
`LEGACY_ROUTE_IMPORTS` for routes. Both lists follow the same three rules: an
unlisted import fails, a stale entry fails (so removing the import forces
removing the entry), and every entry names `#<issue>`.

## Alternatives

- Keep the flat layout: merge conflicts and an undirected dependency graph
  grow with each new feature.
- Merge `chat` and `conversations` into one package: simpler now, but
  `chat` becomes the largest package. Kept separate: chat runs a turn,
  conversations stores and lists them.
- An ORM or a repository framework: breaks the no-ORM rule for no gain at
  this size.

## Consequences

- The move is a series of small refactoring PRs, each keeping every URL,
  response and stored row the same and each passing the existing tests.
- The step that moves `answering/` and `ingest/` touches the answer path:
  run the eval and compare with the noise floor.
- A new feature is a copy of the four-file pattern, not a design decision.
- OPEN QUESTION: settings library (`pydantic-settings` as a new dependency,
  or a frozen dataclass).
- The job runner is decided (#101): a Postgres `jobs` table, one API
  process and one worker thread (`infra/jobs.py`, behind the `JobRunner`
  protocol in `core/protocols.py`), at most one active job per kind enforced by
  a partial unique index. Startup marks every `queued` or `running` job failed
  (`interrupted by restart`), and `submit` fails an active row whose `runner_id`
  is not this process's, so **background jobs assume a single API
  process**: with several workers, a restarting one would fail another's live
  job. Whether re-index needs a real queue is decided in F43.
- The connection pool is decided: `infra/db.py` (`make_pool`) is the layer's
  first file, composed in `api/app.py`. `plumbline/db.py` (`database_url()`,
  used by the eval runner and migrations) converges with it later.

## Known gaps

- Until #99, two layers write `documents` and `chunks`: the ingest pipeline
  (`ingest/pipeline.py`) inserts them and `features/documents/repo.py` deletes them.
- `service.py` may import `psycopg` "for type hints only" (table above), but
  `tests/test_boundaries.py` only checks that the import is allowed, not how it
  is used. Both services today use a plain `import psycopg` for annotations.
  Enforcing "`psycopg` only inside `if TYPE_CHECKING:`" would need a small AST
  check and a change to both services; not done yet.
