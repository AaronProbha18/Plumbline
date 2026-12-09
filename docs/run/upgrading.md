# Upgrading

Plumbline is pre-alpha, so back up your data before you upgrade (see
[Your data](your-data.md)).

To move to a newer version, from the folder you downloaded Plumbline into:

```bash
git pull
docker compose pull
docker compose up
```

The second command downloads the newest image, and each start updates
the database to the shape the new version needs. Your documents,
questions and answers stay in the database's Docker volume, which a new
image doesn't touch.

To stay on one version, or to go back to an earlier one, set
`PLUMBLINE_TAG` in your `.env` to that version (for example
`PLUMBLINE_TAG=0.1.0`) and run `docker compose pull` and `docker compose up`.
Without it, Plumbline follows `latest`.

Two things to watch for:

- **New settings.** A new version can add settings. Compare your `.env`
  with the new `.env.example`, and check [Configuration](configuration.md).
- **Embedding model recorded.** The first start of this version records the
  current `PLUMBLINE_EMBEDDINGS` on the documents you already have, because
  Plumbline can't know which model indexed them. Start it with the model that
  did, or the warning described in
  [Troubleshooting](troubleshooting.md#embedding-model-mismatch) can't tell
  that your documents need adding again.
- **A different embedding model.** The database is built for one embedding
  model's vector size. Changing the model needs a fresh database; see
  [Troubleshooting](troubleshooting.md).
