"""Every account has money available, starting at $100 (task 17).

Revision ID: 0006
Revises: 0005
Created: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USD = sa.Numeric(precision=10, scale=2)


def upgrade() -> None:
    op.execute("UPDATE account SET money_usd = 100 WHERE money_usd IS NULL")
    op.alter_column("account", "money_usd", existing_type=USD, nullable=False,
                    server_default=sa.text("100"))


def downgrade() -> None:
    op.alter_column("account", "money_usd", existing_type=USD, nullable=True,
                    server_default=None)
