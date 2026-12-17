"""Database tables. Every change here needs a migration: `python run.py migration "what changed"`.

The tables arrive with their tasks (11 and later), so for now there are none.
"""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Fixed names for keys and indexes, so migrations can always find and drop them.
NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)
