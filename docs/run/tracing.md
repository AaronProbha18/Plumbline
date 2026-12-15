# Tracing with a local Langfuse

Plumbline can send a trace of each answer (what went into and out of the
model) to [Langfuse](https://langfuse.com). This page runs Langfuse on your
own machine, next to Plumbline, so the traces stay on it.

<!-- Remove this note when #205 lands. -->
!!! warning "Export arrives with #205"

    This page sets up the Langfuse side only. Plumbline sends traces once the
    tracing settings from #205 are in a release. Until then, the
    `PLUMBLINE_TRACE*` settings below do nothing.

!!! danger "Local only"

    The passwords and keys in this stack are placeholders, such as an
    encryption key of all zeros. Change all of these before exposing it
    anywhere. Langfuse's web page and file store are opened on `127.0.0.1`
    only.

## What it needs

Langfuse runs six services: web, worker, Postgres, ClickHouse, MinIO and
Redis. ClickHouse is the heavy one: it stores every trace and grows with
use.

- **Memory:** about 2 GB right after start on a test machine (web about
  1 GB, worker about 450 MB, ClickHouse about 270 MB), more as traces
  build up. Langfuse recommends at least 4 cores and 16 GB of memory for
  its Docker Compose setup.
- **Disk:** about 1 GB of images to download, then ClickHouse and MinIO
  data. Langfuse recommends 100 GB of disk.

Don't start it on a small laptop just to look around: Plumbline and its
model need that memory too.

## Start it

From the repository:

```bash
docker compose --profile tracing up -d
```

`docker compose up` without `--profile tracing`, and the one-command
install, never start it.

1. Open <http://localhost:3000> and sign up. The account lives only in
   this Langfuse.
2. Create an organisation and a project.
3. In the project's settings, create an API key pair.
4. Set these for Plumbline:

    | Setting | Value |
    | --- | --- |
    | `PLUMBLINE_TRACE` | `metadata` or `full` (see below) |
    | `PLUMBLINE_TRACE_ENDPOINT` | `http://langfuse-web:3000/api/public/otel` when Plumbline runs in this Compose project, or `http://localhost:3000/api/public/otel` when it runs on the host (#205 confirms the exact path) |
    | `PLUMBLINE_LANGFUSE_PUBLIC_KEY` | the public key |
    | `PLUMBLINE_LANGFUSE_SECRET_KEY` | the secret key |

## What is sent

- **`metadata`** (recommended): model, parameters, token counts, times,
  scores and outcomes. No question, passage or answer text.
- **`full`**: everything in `metadata`, plus the question, the retrieved
  passages and the answer. Choose it only on purpose.

## Privacy

- Plumbline's **Delete everything** (Settings, Your data) does not delete
  anything already sent to Langfuse. Delete it in Langfuse.
- With a Langfuse you don't run yourself (Langfuse Cloud), `full` sends
  document passages and questions off your machine, to a third party.
- Langfuse's own usage telemetry is turned off in this stack.

## Stop it

Stop Langfuse and keep its traces:

```bash
docker compose --profile tracing stop langfuse-web langfuse-worker langfuse-postgres langfuse-clickhouse langfuse-minio langfuse-redis
```

To delete the traces as well, remove those containers and Langfuse's
volumes only. The volume names start with the Compose project name, which
is the repository folder's name unless you set one (`docker volume ls`
shows them):

```bash
docker compose --profile tracing rm -sf langfuse-web langfuse-worker langfuse-postgres langfuse-clickhouse langfuse-minio langfuse-redis
docker volume rm plumbline_langfuse_postgres plumbline_langfuse_clickhouse plumbline_langfuse_clickhouse_logs plumbline_langfuse_minio plumbline_langfuse_redis
```

Don't use `docker compose down -v` for this: it also deletes Plumbline's
own database.

## Versions and licence

Pinned to Langfuse 4.97.0, with the service versions from Langfuse's own
`docker-compose.yml` at that release (ClickHouse 26.3.62.3, Postgres
17.12, Redis 7.4.12, MinIO pinned by digest). Langfuse's code is under the
MIT licence except the `ee/` folders, which are under a separate licence
and turn on only with a Langfuse licence key; the images used here contain
both, and this stack uses no licence key. Source:
[Langfuse LICENSE](https://github.com/langfuse/langfuse/blob/main/LICENSE).
