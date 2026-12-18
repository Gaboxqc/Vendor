"""Purchases and sales (task 22).

Revision ID: 0009
Revises: 0008
Created: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "purchase",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("paid_usd", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("shipping_usd", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("expected_profit_usd", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("bought_on", sa.Date(), nullable=False),
        sa.CheckConstraint("quantity BETWEEN 1 AND 99", name=op.f("ck_purchase_quantity_1_to_99")),
        sa.CheckConstraint("paid_usd > 0", name=op.f("ck_purchase_paid_above_zero")),
        sa.ForeignKeyConstraint(
            ["account_id"], ["account.id"],
            name=op.f("fk_purchase_account_id_account"), ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["product_id"], ["product.id"], name=op.f("fk_purchase_product_id_product"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_purchase")),
    )
    op.create_index(op.f("ix_purchase_account_id"), "purchase", ["account_id"])
    op.create_index(op.f("ix_purchase_product_id"), "purchase", ["product_id"])
    op.create_table(
        "sale",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("purchase_id", sa.Integer(), nullable=False),
        sa.Column("price_nio", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("nio_per_usd", sa.Numeric(precision=10, scale=4), nullable=False),
        sa.Column("sale_cost_usd", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("sold_on", sa.Date(), nullable=False),
        sa.CheckConstraint("price_nio > 0", name=op.f("ck_sale_price_above_zero")),
        sa.ForeignKeyConstraint(
            ["purchase_id"], ["purchase.id"],
            name=op.f("fk_sale_purchase_id_purchase"), ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sale")),
    )
    op.create_index(op.f("ix_sale_purchase_id"), "sale", ["purchase_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_sale_purchase_id"), table_name="sale")
    op.drop_table("sale")
    op.drop_index(op.f("ix_purchase_product_id"), table_name="purchase")
    op.drop_index(op.f("ix_purchase_account_id"), table_name="purchase")
    op.drop_table("purchase")
