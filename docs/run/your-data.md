# Your data

## Where it is stored

Plumbline keeps everything in its database, which runs in Docker and stores
its files in a Docker volume named `pgdata` (Docker puts the folder name in
front of it). What is stored there:

- For each document you add: its title, file name and the text of its
  passages, with the numbers Plumbline searches by. The original file isn't
  kept.
- Your questions and the answers, with the citations (including the passages
  quoted in them) and the models used.
- Your ratings of answers and any comments you wrote.
- Notes on unanswered questions you dismissed.

Stopping Plumbline with ++ctrl+c++, or with `docker compose down`, keeps
the volume.

!!! warning "Data loss"

    `docker compose down -v` deletes the volume, and with it everything
    above.

## Retention

Plumbline has no retention limit yet: questions, answers and ratings stay
until you delete the database. There is no setting to expire them.

## Back up

With Plumbline's database running, from the folder you downloaded
Plumbline into:

```bash
docker compose exec -T db pg_dump -U plumbline -d plumbline > backup.sql
```

Use `-U` and `-d` with your `POSTGRES_USER` and `POSTGRES_DB` if you
changed them. Run this in a Unix-style shell (on Windows, Git Bash or WSL):
PowerShell's `>` rewrites the file's text encoding.

## Restore

Restoring needs an empty database:

```bash
docker compose down -v        # deletes the current data
docker compose up -d db
docker compose exec -T db psql -U plumbline -d plumbline < backup.sql
docker compose up
```

## Delete everything

!!! warning "Data loss"

    `docker compose down -v` removes the database volume.

To delete one document, use the Documents page in Plumbline. That removes the document's
passages, including the ones quoted in saved answers; the answers themselves
and each citation's title and location are kept.
