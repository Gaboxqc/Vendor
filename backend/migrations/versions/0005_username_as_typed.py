"""Keep usernames as typed; unique without regard to capitals.

Revision ID: 0005
Revises: 0004
Created: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("uq_account_username"), "account", type_="unique")
    op.create_index(
        "uq_account_username_lower", "account", [sa.text("lower(username)")], unique=True
    )


def downgrade() -> None:
    op.drop_index("uq_account_username_lower", table_name="account")
    op.execute("UPDATE account SET username = lower(username)")
    op.create_unique_constraint(op.f("uq_account_username"), "account", ["username"])
