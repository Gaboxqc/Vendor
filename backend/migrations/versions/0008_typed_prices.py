"""Local prices typed by sellers (task 19).

Revision ID: 0008
Revises: 0007
Created: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "typed_price",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("price_nio", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("seen_at", sa.String(length=20), nullable=False),
        sa.Column("typed", sa.DateTime(timezone=True), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.CheckConstraint("price_nio > 0", name=op.f("ck_typed_price_price_above_zero")),
        sa.CheckConstraint(
            "seen_at IN ('marketplace', 'encuentra24', 'other_shop')",
            name=op.f("ck_typed_price_known_place"),
        ),
        sa.ForeignKeyConstraint(
            ["account_id"], ["account.id"],
            name=op.f("fk_typed_price_account_id_account"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"], ["product.id"],
            name=op.f("fk_typed_price_product_id_product"), ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_typed_price")),
    )
    op.create_index(op.f("ix_typed_price_account_id"), "typed_price", ["account_id"])
    op.create_index(op.f("ix_typed_price_product_id"), "typed_price", ["product_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_typed_price_product_id"), table_name="typed_price")
    op.drop_index(op.f("ix_typed_price_account_id"), table_name="typed_price")
    op.drop_table("typed_price")
