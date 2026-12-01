"""Create initial CribHaulr schema.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

uuid_type = postgresql.UUID(as_uuid=True)
jsonb_type = postgresql.JSONB(astext_type=sa.Text())
timestamp_type = sa.DateTime(timezone=True)


def _timestamps() -> list[sa.Column]:
    return [
        sa.Column("created_at", timestamp_type, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", timestamp_type, server_default=sa.text("now()"), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("id", uuid_type, primary_key=True, nullable=False),
        sa.Column("name", sa.String(160)),
        sa.Column("phone", sa.String(32)),
        sa.Column("role", sa.String(16), server_default=sa.text("'customer'"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("role IN ('customer', 'staff', 'owner')", name="ck_profiles_role"),
    )
    op.create_table(
        "products",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("sku", sa.String(80), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("price_paise", sa.Integer(), nullable=False),
        sa.Column("mrp_paise", sa.Integer(), nullable=False),
        sa.Column("cost_paise", sa.Integer(), nullable=False),
        sa.Column("stock", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("low_stock_threshold", sa.Integer(), server_default=sa.text("5"), nullable=False),
        sa.Column("images", jsonb_type, server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("price_paise >= 0", name="ck_products_price_nonnegative"),
        sa.CheckConstraint("mrp_paise >= 0", name="ck_products_mrp_nonnegative"),
        sa.CheckConstraint("cost_paise >= 0", name="ck_products_cost_nonnegative"),
        sa.CheckConstraint("stock >= 0", name="ck_products_stock_nonnegative"),
        sa.CheckConstraint("low_stock_threshold >= 0", name="ck_products_low_stock_nonnegative"),
    )
    op.create_index("ix_products_sku", "products", ["sku"], unique=True)
    op.create_index("ix_products_category", "products", ["category"])
    op.create_index("ix_products_is_active", "products", ["is_active"])

    op.create_table(
        "addresses",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("phone", sa.String(32), nullable=False),
        sa.Column("address_line1", sa.String(255), nullable=False),
        sa.Column("address_line2", sa.String(255)),
        sa.Column("city", sa.String(120), nullable=False),
        sa.Column("state", sa.String(120), nullable=False),
        sa.Column("postal_code", sa.String(16), nullable=False),
        sa.Column("country", sa.String(2), server_default=sa.text("'IN'"), nullable=False),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_addresses_user_id", "addresses", ["user_id"])

    op.create_table(
        "boxes",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("owner_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="SET NULL")),
        sa.Column("guest_token", sa.String(128)),
        sa.Column("space", sa.String(80), nullable=False),
        sa.Column("budget_tier", sa.Integer(), nullable=False),
        sa.Column("vibe", sa.String(80), nullable=False),
        sa.Column("total_paise", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("vibe_score", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("share_slug", sa.String(100)),
        *_timestamps(),
        sa.CheckConstraint("budget_tier > 0", name="ck_boxes_budget_tier_positive"),
        sa.CheckConstraint("total_paise >= 0", name="ck_boxes_total_nonnegative"),
        sa.CheckConstraint("vibe_score >= 0 AND vibe_score <= 100", name="ck_boxes_vibe_score_range"),
        sa.CheckConstraint("owner_id IS NOT NULL OR guest_token IS NOT NULL", name="ck_boxes_owner_or_guest"),
    )
    op.create_index("ix_boxes_owner_id", "boxes", ["owner_id"])
    op.create_index("ix_boxes_guest_token", "boxes", ["guest_token"])
    op.create_index("ix_boxes_share_slug", "boxes", ["share_slug"], unique=True)

    op.create_table(
        "orders",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("user_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="SET NULL")),
        sa.Column("address_snapshot", jsonb_type, nullable=False),
        sa.Column("subtotal_paise", sa.Integer(), nullable=False),
        sa.Column("discount_paise", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("shipping_paise", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("total_paise", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("payment_method", sa.String(32), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("subtotal_paise >= 0", name="ck_orders_subtotal_nonnegative"),
        sa.CheckConstraint("discount_paise >= 0", name="ck_orders_discount_nonnegative"),
        sa.CheckConstraint("shipping_paise >= 0", name="ck_orders_shipping_nonnegative"),
        sa.CheckConstraint("total_paise >= 0", name="ck_orders_total_nonnegative"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_orders_user_id", "orders", ["user_id"])
    op.create_index("ix_orders_status", "orders", ["status"])

    op.create_table(
        "product_vibes",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("product_id", uuid_type, sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("vibe", sa.String(80), nullable=False),
        sa.Column("weight", sa.Numeric(3, 2), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("weight >= 0 AND weight <= 1", name="ck_product_vibes_weight"),
        sa.UniqueConstraint("product_id", "vibe", name="uq_product_vibes_product_vibe"),
    )
    op.create_index("ix_product_vibes_product_id", "product_vibes", ["product_id"])
    op.create_index("ix_product_vibes_vibe", "product_vibes", ["vibe"])

    op.create_table(
        "box_items",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("box_id", uuid_type, sa.ForeignKey("boxes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", uuid_type, sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("qty > 0", name="ck_box_items_qty_positive"),
        sa.UniqueConstraint("box_id", "product_id", name="uq_box_items_box_product"),
    )
    op.create_index("ix_box_items_box_id", "box_items", ["box_id"])
    op.create_index("ix_box_items_product_id", "box_items", ["product_id"])

    op.create_table(
        "order_items",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("order_id", uuid_type, sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", uuid_type, sa.ForeignKey("products.id", ondelete="SET NULL")),
        sa.Column("name_snapshot", sa.String(200), nullable=False),
        sa.Column("unit_price_paise", sa.Integer(), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("unit_price_paise >= 0", name="ck_order_items_price_nonnegative"),
        sa.CheckConstraint("qty > 0", name="ck_order_items_qty_positive"),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])
    op.create_index("ix_order_items_product_id", "order_items", ["product_id"])

    op.create_table(
        "payments",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("order_id", uuid_type, sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("razorpay_order_id", sa.String(100)),
        sa.Column("razorpay_payment_id", sa.String(100)),
        sa.Column("status", sa.String(32), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_payments_order_id", "payments", ["order_id"], unique=True)
    op.create_index("ix_payments_razorpay_order_id", "payments", ["razorpay_order_id"], unique=True)
    op.create_index("ix_payments_razorpay_payment_id", "payments", ["razorpay_payment_id"], unique=True)
    op.create_index("ix_payments_status", "payments", ["status"])

    op.create_table(
        "stock_movements",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("product_id", uuid_type, sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("qty_change", sa.Integer(), nullable=False),
        sa.Column("stock_after", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column("order_id", uuid_type, sa.ForeignKey("orders.id", ondelete="SET NULL")),
        sa.Column("user_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="SET NULL")),
        *_timestamps(),
        sa.CheckConstraint("qty_change <> 0", name="ck_stock_movements_qty_nonzero"),
        sa.CheckConstraint("stock_after >= 0", name="ck_stock_movements_stock_nonnegative"),
    )
    op.create_index("ix_stock_movements_product_id", "stock_movements", ["product_id"])
    op.create_index("ix_stock_movements_type", "stock_movements", ["type"])
    op.create_index("ix_stock_movements_order_id", "stock_movements", ["order_id"])
    op.create_index("ix_stock_movements_user_id", "stock_movements", ["user_id"])


def downgrade() -> None:
    op.drop_table("stock_movements")
    op.drop_table("payments")
    op.drop_table("order_items")
    op.drop_table("box_items")
    op.drop_table("product_vibes")
    op.drop_table("orders")
    op.drop_table("boxes")
    op.drop_table("addresses")
    op.drop_table("products")
    op.drop_table("profiles")
