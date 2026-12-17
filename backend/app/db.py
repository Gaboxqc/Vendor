"""Where the database is. Its address always comes from the environment, never from the repo."""

import os
from functools import cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError


class DatabaseNotConfiguredError(RuntimeError):
    """DATABASE_URL is missing."""


def database_url() -> str:
    """The database address. On the PC, `python run.py dev` writes it into `.env`. On Render it is
    pasted exactly as Neon gives it (`postgresql://...`), so the driver is added here."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise DatabaseNotConfiguredError(
            "DATABASE_URL is not set. On the PC, run `python run.py dev` once from the top folder."
        )
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url.removeprefix(prefix)
    return url


def make_engine() -> Engine:
    return create_engine(
        database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 10}
    )


@cache
def engine() -> Engine:
    """The app's one engine, made the first time it is needed."""
    return make_engine()


def database_answers() -> bool:
    """True if the database runs a trivial query. Never raises."""
    try:
        with engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except (SQLAlchemyError, DatabaseNotConfiguredError):
        return False
    return True
