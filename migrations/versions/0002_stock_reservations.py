"""Add inventory reservation tracking.

Revision ID: 0002_stock_reservations
Revises: 0001_initial_schema
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_stock_reservations"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "products",
        sa.Column("reserved_stock", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )
    op.create_check_constraint(
        "ck_products_reserved_stock_nonnegative", "products", "reserved_stock >= 0"
    )
    op.create_check_constraint(
        "ck_products_reserved_stock_lte_stock",
        "products",
        "reserved_stock <= stock",
    )
    op.create_table(
        "stock_reservations",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            primary_key=True,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("profiles.id", ondelete="SET NULL"),
        ),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("qty > 0", name="ck_stock_reservations_qty_positive"),
        sa.UniqueConstraint(
            "order_id", "product_id", name="uq_stock_reservations_order_product"
        ),
    )
    op.create_index("ix_stock_reservations_product_id", "stock_reservations", ["product_id"])
    op.create_index("ix_stock_reservations_order_id", "stock_reservations", ["order_id"])
    op.create_index("ix_stock_reservations_user_id", "stock_reservations", ["user_id"])
    op.create_index("ix_stock_reservations_expires_at", "stock_reservations", ["expires_at"])
    op.create_index("ix_stock_reservations_released_at", "stock_reservations", ["released_at"])


def downgrade() -> None:
    op.drop_table("stock_reservations")
    op.drop_constraint(
        "ck_products_reserved_stock_lte_stock", "products", type_="check"
    )
    op.drop_constraint(
        "ck_products_reserved_stock_nonnegative", "products", type_="check"
    )
    op.drop_column("products", "reserved_stock")
