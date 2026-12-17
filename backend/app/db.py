"""Where the database is. Its address always comes from the environment, never from the repo."""

import os

from sqlalchemy import Engine, create_engine


class DatabaseNotConfiguredError(RuntimeError):
    """DATABASE_URL is missing."""


def database_url() -> str:
    """The database address. On the PC, `python run.py dev` writes it into `.env`."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise DatabaseNotConfiguredError(
            "DATABASE_URL is not set. On the PC, run `python run.py dev` once from the top folder."
        )
    return url


def make_engine() -> Engine:
    return create_engine(database_url(), pool_pre_ping=True)
