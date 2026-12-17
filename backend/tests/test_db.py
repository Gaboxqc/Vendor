import pytest

from app.db import DatabaseNotConfiguredError, database_url


def test_database_url_comes_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user@localhost/vendor")

    assert database_url() == "postgresql+psycopg://user@localhost/vendor"


def test_missing_database_url_says_how_to_fix_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(DatabaseNotConfiguredError, match=r"run\.py dev"):
        database_url()
