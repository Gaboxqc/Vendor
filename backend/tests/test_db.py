from collections.abc import Iterator

import pytest

from app import db
from app.db import DatabaseNotConfiguredError, database_url


@pytest.fixture(autouse=True)
def fresh_engine() -> Iterator[None]:
    db.engine.cache_clear()
    yield
    db.engine.cache_clear()


def test_database_url_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user@localhost/vendor")

    assert database_url() == "postgresql+psycopg://user@localhost/vendor"


@pytest.mark.parametrize("scheme", ["postgresql", "postgres"])
def test_neon_address_gets_the_psycopg_driver(
    monkeypatch: pytest.MonkeyPatch, scheme: str
) -> None:
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://user@example.neon.tech/vendor?sslmode=require")

    assert database_url() == "postgresql+psycopg://user@example.neon.tech/vendor?sslmode=require"


def test_missing_database_url_says_how_to_fix_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(DatabaseNotConfiguredError, match=r"run\.py dev"):
        database_url()


def test_no_database_url_means_the_database_does_not_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert db.database_answers() is False


def test_unreachable_database_does_not_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    # Port 1 on this machine refuses at once: no network needed.
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody@127.0.0.1:1/none")

    assert db.database_answers() is False
