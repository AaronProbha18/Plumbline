"""The database connection pool, built at the composition root."""

from psycopg_pool import ConnectionPool

from plumbline.core.settings import Settings


def make_pool(settings: Settings) -> ConnectionPool:
    # open=False: nothing connects at construction; the app's lifespan opens it.
    return ConnectionPool(
        settings.database_url,
        min_size=settings.db_pool_min,
        max_size=settings.db_pool_max,
        kwargs={
            "autocommit": True,
            "connect_timeout": 5,
            "options": "-c TimeZone=UTC",
        },
        check=ConnectionPool.check_connection,
        open=False,
    )
