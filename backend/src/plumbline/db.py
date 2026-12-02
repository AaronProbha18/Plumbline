"""Database location, shared by the API, migrations, eval runner and tests."""

from plumbline.core.settings import Settings


def database_url() -> str:
    return Settings.from_env().database_url
