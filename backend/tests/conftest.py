"""The test database, shared by every test that needs one. Built from the migrations."""

import os
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text, update

from app import db
from app.models import RuleSettings
from app.rule import DEFAULT_SETTINGS

BACKEND = Path(__file__).parent.parent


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
                 " typed_price"
                 " RESTART IDENTITY CASCADE")
        )
        # The settings row stays, back at the numbers the migration gives it.
        connection.execute(
            update(RuleSettings).where(RuleSettings.id == 1).values(**asdict(DEFAULT_SETTINGS))
        )
    yield engine
