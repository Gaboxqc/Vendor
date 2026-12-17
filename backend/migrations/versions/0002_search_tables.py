"""The search tables: product, deal, shop_item, match and source_run (task 11).

Revision ID: 0002
Revises: 0001
Created: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "product",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("brand", sa.String(length=50), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=True),
        sa.Column("is_phone", sa.Boolean(), nullable=False),
        sa.Column("weight_lb", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("weight_source", sa.String(length=20), nullable=True),
        sa.Column("created", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product")),
        sa.UniqueConstraint("key", name=op.f("uq_product_key")),
    )
    op.create_table(
        "shop_item",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("shop", sa.String(length=30), nullable=False),
        sa.Column("shop_product_id", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("price_nio", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("in_stock", sa.Boolean(), nullable=False),
        sa.Column("url", sa.String(length=1000), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shop_item")),
        sa.UniqueConstraint("shop", "shop_product_id", "title", name="uq_shop_item"),
    )
    op.create_table(
        "source_run",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("site", sa.String(length=30), nullable=False),
        sa.Column("started", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ok", sa.Boolean(), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_run")),
    )
    op.create_index(op.f("ix_source_run_site"), "source_run", ["site"], unique=False)
    op.create_table(
        "deal",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("price_usd", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("usual_usd", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("url", sa.String(length=1000), nullable=False),
        sa.Column("image_url", sa.String(length=1000), nullable=True),
        sa.Column("posted", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_deal_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_deal")),
        sa.UniqueConstraint("url", name=op.f("uq_deal_url")),
    )
    op.create_index(op.f("ix_deal_product_id"), "deal", ["product_id"], unique=False)
    op.create_table(
        "match",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("shop_item_id", sa.Integer(), nullable=False),
        sa.Column("rejected", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_match_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["shop_item_id"],
            ["shop_item.id"],
            name=op.f("fk_match_shop_item_id_shop_item"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_match")),
        sa.UniqueConstraint("product_id", "shop_item_id", name="uq_match"),
    )
    op.create_index(op.f("ix_match_product_id"), "match", ["product_id"], unique=False)
    op.create_index(op.f("ix_match_shop_item_id"), "match", ["shop_item_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_match_shop_item_id"), table_name="match")
    op.drop_index(op.f("ix_match_product_id"), table_name="match")
    op.drop_table("match")
    op.drop_index(op.f("ix_deal_product_id"), table_name="deal")
    op.drop_table("deal")
    op.drop_index(op.f("ix_source_run_site"), table_name="source_run")
    op.drop_table("source_run")
    op.drop_table("shop_item")
    op.drop_table("product")
