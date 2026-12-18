"""The test database, shared by every test that needs one. Built from the migrations."""

import os
import secrets
from collections.abc import Iterator
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text, update

from app import db
from app.accounts import create_account, set_money
from app.api import get_clock, get_engine
from app.main import app
from app.models import RuleSettings
from app.rule import DEFAULT_SETTINGS

BACKEND = Path(__file__).parent.parent
NOW = datetime(2026, 12, 17, 18, tzinfo=UTC)  # noon in Managua


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """The test database, built from the migrations."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("TEST_DATABASE_URL is not set. CI must start a PostgreSQL.")
        pytest.skip("TEST_DATABASE_URL is not set. Run `python run.py dev` once to create it.")
    old = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = url
    try:
        config = Config(str(BACKEND / "alembic.ini"))
        command.upgrade(config, "head")
        engine = db.make_engine()
    finally:
        if old is None:
            del os.environ["DATABASE_URL"]
        else:
            os.environ["DATABASE_URL"] = old
    yield engine
    engine.dispose()


@pytest.fixture
def database(engine: Engine) -> Iterator[Engine]:
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE product, deal, shop_item, match, source_run, account, session,"
                 " typed_price, purchase, sale"
                 " RESTART IDENTITY CASCADE")
        )
        # The settings row stays, back at the numbers the migration gives it.
        connection.execute(
            update(RuleSettings).where(RuleSettings.id == 1).values(**asdict(DEFAULT_SETTINGS))
        )
    yield engine


# Two sellers, "ana" and "luis", with $1,000 each. Passwords are made fresh for each run: the repo
# is public.
PASSWORD = secrets.token_urlsafe(12)


def browser(username: str) -> TestClient:
    """A browser logged in as `username`. HTTPS, because the session cookie is Secure."""
    client = TestClient(app, base_url="https://testserver")
    response = client.post("/api/login", json={"username": username, "password": PASSWORD})
    assert response.status_code == 200
    return client


@pytest.fixture
def ids(database: Engine) -> Iterator[dict[str, int]]:
    app.dependency_overrides[get_engine] = lambda: database
    app.dependency_overrides[get_clock] = lambda: lambda: NOW
    found = {}
    for name in ("ana", "luis"):
        found[name] = create_account(database, name, PASSWORD, NOW)
        set_money(database, found[name], Decimal("1000"))
    yield found
    app.dependency_overrides.clear()


@pytest.fixture
def ana(ids: dict[str, int]) -> TestClient:
    return browser("ana")


@pytest.fixture
def luis(ids: dict[str, int]) -> TestClient:
    return browser("luis")


