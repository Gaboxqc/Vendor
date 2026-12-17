"""The shared settings of the buying rule, one row the admin edits (task 18).

Revision ID: 0007
Revises: 0006
Created: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

USD = sa.Numeric(precision=10, scale=2)
SHARE = sa.Numeric(precision=6, scale=4)
RATE = sa.Numeric(precision=10, scale=4)


def upgrade() -> None:
    op.create_table(
        "settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shipping_per_lb", USD, nullable=False),
        sa.Column("phone_shipping", USD, nullable=False),
        sa.Column("profit_share", SHARE, nullable=False),
        sa.Column("min_profit", USD, nullable=False),
        sa.Column("under_cheapest", SHARE, nullable=False),
        sa.Column("sale_cost", USD, nullable=False),
        sa.Column("nio_per_usd", RATE, nullable=False),
        sa.CheckConstraint("id = 1", name=op.f("ck_settings_one_row")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_settings")),
    )
    # The numbers confirmed in requirements.md, the same ones rule.py had built in.
    op.execute(
        "INSERT INTO settings (id, shipping_per_lb, phone_shipping, profit_share, min_profit,"
        " under_cheapest, sale_cost, nio_per_usd) VALUES (1, 7, 35, 0.25, 15, 0.08, 3, 36.6243)"
    )


def downgrade() -> None:
    op.drop_table("settings")
