"""Postgres + pgvector connection pool.

Single global pool, opened lazily on first use. Callers grab a connection
via `with get_pool().connection() as conn:` — psycopg manages the rest.
"""
from __future__ import annotations

from functools import lru_cache

from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from app.config import settings


def _configure_connection(conn) -> None:
    register_vector(conn)


@lru_cache(maxsize=1)
def get_pool() -> ConnectionPool:
    pool = ConnectionPool(
        conninfo=settings.database_url,
        min_size=1,
        max_size=8,
        configure=_configure_connection,
        open=True,
    )
    return pool


def close_pool() -> None:
    if get_pool.cache_info().currsize:
        get_pool().close()
        get_pool.cache_clear()
