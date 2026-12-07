# Upgrading

Plumbline is pre-alpha, so back up your data before you upgrade (see
[Your data](your-data.md)).

To move to a newer version, from the folder you downloaded Plumbline into:

```bash
git pull
docker compose up --build
```

The second command rebuilds Plumbline, and each start updates the database
to the shape the new version needs. Your documents, questions and answers
stay in the database's Docker volume, which a rebuild doesn't touch.

Two things to watch for:

- **New settings.** A new version can add settings. Compare your `.env`
  with the new `.env.example`, and check [Configuration](configuration.md).
- **A different embedding model.** The database is built for one embedding
  model's vector size. Changing the model needs a fresh database; see
  [Troubleshooting](troubleshooting.md).

Upgrading will change once Plumbline is published as a ready-made image:
you will pull that image instead. This page will be updated then.
