"""Start: an empty database. The first tables come with task 11.

Revision ID: 0001
Revises:
Created: 2026-12-17
"""

from collections.abc import Sequence

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
