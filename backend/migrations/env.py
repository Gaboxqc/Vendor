"""Runs migrations against DATABASE_URL."""

from logging.config import fileConfig

from alembic import context

from app.db import make_engine
from app.models import Base

if context.config.config_file_name is not None:
    # Keep the app's loggers working when the tests run migrations in the same process.
    fileConfig(context.config.config_file_name, disable_existing_loggers=False)

with make_engine().connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()
