"""Expand schema to full CribHaulr production models.

Revision ID: 0004_full_schema
Revises: 0003_admin_events_audit
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_full_schema"
down_revision = "0003_admin_events_audit"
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
    # profiles
    op.drop_constraint("ck_profiles_role", "profiles", type_="check")
    op.create_check_constraint(
        "ck_profiles_role",
        "profiles",
        "role IN ('customer', 'admin', 'staff', 'manager', 'owner')",
    )
    op.add_column("profiles", sa.Column("college", sa.String(200), nullable=True))
    op.add_column("profiles", sa.Column("referral_code", sa.String(32), nullable=True))
    op.add_column(
        "profiles",
        sa.Column("referred_by", uuid_type, sa.ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_profiles_referral_code", "profiles", ["referral_code"], unique=True)
    op.create_index("ix_profiles_referred_by", "profiles", ["referred_by"])

    # addresses
    op.add_column("addresses", sa.Column("hostel_block", sa.String(160), nullable=True))
    op.add_column("addresses", sa.Column("room_no", sa.String(64), nullable=True))

    # vibes
    op.create_table(
        "vibes",
        sa.Column("id", sa.String(80), primary_key=True, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("tagline", sa.String(240), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("palette", jsonb_type, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        *_timestamps(),
    )
    op.create_index("ix_vibes_is_active", "vibes", ["is_active"])

    # products
    op.add_column("products", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("products", sa.Column("gst_rate", sa.Integer(), server_default=sa.text("18"), nullable=False))
    op.add_column("products", sa.Column("sprite_url", sa.String(255), nullable=True))
    op.add_column(
        "products",
        sa.Column("space_anchors", jsonb_type, server_default=sa.text("'{}'::jsonb"), nullable=False),
    )
    op.add_column(
        "products",
        sa.Column(
            "tags",
            postgresql.ARRAY(sa.String(64)),
            server_default=sa.text("'{}'::varchar[]"),
            nullable=False,
        ),
    )
    op.add_column("products", sa.Column("is_popular", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("products", sa.Column("deleted_at", timestamp_type, nullable=True))
    op.create_check_constraint("ck_products_gst_rate_range", "products", "gst_rate >= 0 AND gst_rate <= 100")
    op.create_index("ix_products_deleted_at", "products", ["deleted_at"])

    # boxes & box_items
    op.add_column("boxes", sa.Column("name", sa.String(160), nullable=True))
    op.add_column("boxes", sa.Column("status", sa.String(24), server_default=sa.text("'draft'"), nullable=False))
    op.add_column("boxes", sa.Column("invite_token", sa.String(100), nullable=True))
    op.create_check_constraint("ck_boxes_status", "boxes", "status IN ('draft', 'saved', 'ordered')")
    op.create_index("ix_boxes_status", "boxes", ["status"])
    op.create_index("ix_boxes_invite_token", "boxes", ["invite_token"], unique=True)
    op.add_column("box_items", sa.Column("added_by", sa.String(128), nullable=True))

    # box_collaborators
    op.create_table(
        "box_collaborators",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("box_id", uuid_type, sa.ForeignKey("boxes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="CASCADE"), nullable=True),
        sa.Column("guest_token", sa.String(128), nullable=True),
        sa.Column("display_name", sa.String(120), nullable=True),
        sa.Column("role", sa.String(24), server_default=sa.text("'editor'"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("user_id IS NOT NULL OR guest_token IS NOT NULL", name="ck_box_collaborators_actor"),
        sa.CheckConstraint("role IN ('owner', 'editor', 'viewer')", name="ck_box_collaborators_role"),
    )
    op.create_index("ix_box_collaborators_box_id", "box_collaborators", ["box_id"])
    op.create_index("ix_box_collaborators_user_id", "box_collaborators", ["user_id"])
    op.create_index("ix_box_collaborators_guest_token", "box_collaborators", ["guest_token"])

    # box_votes
    op.create_table(
        "box_votes",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("box_id", uuid_type, sa.ForeignKey("boxes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", uuid_type, sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("voter_id", sa.String(128), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("value IN (-1, 1)", name="ck_box_votes_value"),
        sa.UniqueConstraint("box_id", "product_id", "voter_id", name="uq_box_votes_voter"),
    )
    op.create_index("ix_box_votes_box_id", "box_votes", ["box_id"])
    op.create_index("ix_box_votes_product_id", "box_votes", ["product_id"])
    op.create_index("ix_box_votes_voter_id", "box_votes", ["voter_id"])

    # drops & drop_items
    op.create_table(
        "drops",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("subtitle", sa.String(200), nullable=True),
        sa.Column("badge", sa.String(80), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("vibe_id", sa.String(80), nullable=True),
        sa.Column("bundle_price_paise", sa.Integer(), nullable=True),
        sa.Column("banner_image", sa.String(255), nullable=True),
        sa.Column("starts_at", timestamp_type, nullable=False),
        sa.Column("ends_at", timestamp_type, nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("ends_at > starts_at", name="ck_drops_window"),
    )
    op.create_index("ix_drops_slug", "drops", ["slug"], unique=True)
    op.create_index("ix_drops_starts_at", "drops", ["starts_at"])
    op.create_index("ix_drops_ends_at", "drops", ["ends_at"])
    op.create_index("ix_drops_is_active", "drops", ["is_active"])

    op.create_table(
        "drop_items",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("drop_id", uuid_type, sa.ForeignKey("drops.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", uuid_type, sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("drop_price_paise", sa.Integer(), nullable=False),
        sa.Column("drop_stock", sa.Integer(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("drop_price_paise >= 0", name="ck_drop_items_price_nonnegative"),
        sa.CheckConstraint("drop_stock >= 0", name="ck_drop_items_stock_nonnegative"),
        sa.UniqueConstraint("drop_id", "product_id", name="uq_drop_items_drop_product"),
    )
    op.create_index("ix_drop_items_drop_id", "drop_items", ["drop_id"])
    op.create_index("ix_drop_items_product_id", "drop_items", ["product_id"])

    # coupons
    op.create_table(
        "coupons",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("code", sa.String(64), nullable=False),
        sa.Column("type", sa.String(16), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("min_order_paise", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("max_discount_paise", sa.Integer(), nullable=True),
        sa.Column("usage_limit", sa.Integer(), nullable=True),
        sa.Column("used_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("starts_at", timestamp_type, nullable=True),
        sa.Column("expires_at", timestamp_type, nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("type IN ('percent', 'flat')", name="ck_coupons_type"),
        sa.CheckConstraint("value > 0", name="ck_coupons_value_positive"),
        sa.CheckConstraint("min_order_paise >= 0", name="ck_coupons_min_order_nonnegative"),
        sa.CheckConstraint("used_count >= 0", name="ck_coupons_used_count_nonnegative"),
    )
    op.create_index("ix_coupons_code", "coupons", ["code"], unique=True)
    op.create_index("ix_coupons_is_active", "coupons", ["is_active"])

    # orders
    op.add_column("orders", sa.Column("guest_token", sa.String(128), nullable=True))
    op.add_column("orders", sa.Column("guest_email", sa.String(255), nullable=True))
    op.add_column("orders", sa.Column("guest_phone", sa.String(32), nullable=True))
    op.add_column(
        "orders",
        sa.Column("box_id", uuid_type, sa.ForeignKey("boxes.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column("orders", sa.Column("gst_paise", sa.Integer(), server_default=sa.text("0"), nullable=False))
    op.add_column(
        "orders",
        sa.Column("coupon_id", uuid_type, sa.ForeignKey("coupons.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column("orders", sa.Column("tracking_id", sa.String(120), nullable=True))
    op.add_column("orders", sa.Column("courier", sa.String(120), nullable=True))
    op.create_check_constraint("ck_orders_gst_nonnegative", "orders", "gst_paise >= 0")
    op.create_check_constraint(
        "ck_orders_status",
        "orders",
        "status IN ('pending', 'paid', 'packed', 'shipped', 'delivered', 'cancelled', 'refunded')",
    )
    op.create_index("ix_orders_guest_token", "orders", ["guest_token"])
    op.create_index("ix_orders_box_id", "orders", ["box_id"])
    op.create_index("ix_orders_coupon_id", "orders", ["coupon_id"])
    op.create_index("ix_orders_user_status", "orders", ["user_id", "status"])

    # payments
    op.add_column("payments", sa.Column("razorpay_signature", sa.String(256), nullable=True))
    op.add_column("payments", sa.Column("amount_paise", sa.Integer(), server_default=sa.text("0"), nullable=False))
    op.add_column(
        "payments",
        sa.Column("raw_payload", jsonb_type, server_default=sa.text("'{}'::jsonb"), nullable=False),
    )
    op.create_check_constraint("ck_payments_amount_nonnegative", "payments", "amount_paise >= 0")
    op.create_check_constraint(
        "ck_payments_status",
        "payments",
        "status IN ('created', 'authorized', 'captured', 'failed', 'refunded')",
    )

    # referrals
    op.create_table(
        "referrals",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("referrer_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("referred_id", uuid_type, sa.ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reward_paise", sa.Integer(), server_default=sa.text("5000"), nullable=False),
        sa.Column("status", sa.String(24), server_default=sa.text("'pending'"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("reward_paise >= 0", name="ck_referrals_reward_nonnegative"),
        sa.CheckConstraint("status IN ('pending', 'rewarded')", name="ck_referrals_status"),
        sa.CheckConstraint("referrer_id <> referred_id", name="ck_referrals_no_self"),
        sa.UniqueConstraint("referrer_id", "referred_id", name="uq_referrals_pair"),
    )
    op.create_index("ix_referrals_referrer_id", "referrals", ["referrer_id"])
    op.create_index("ix_referrals_referred_id", "referrals", ["referred_id"], unique=True)
    op.create_index("ix_referrals_status", "referrals", ["status"])

    # notifications_log
    op.create_table(
        "notifications_log",
        sa.Column("id", uuid_type, server_default=sa.text("gen_random_uuid()"), primary_key=True),
        sa.Column("order_id", uuid_type, sa.ForeignKey("orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("channel", sa.String(24), nullable=False),
        sa.Column("template", sa.String(120), nullable=False),
        sa.Column("status", sa.String(32), server_default=sa.text("'logged'"), nullable=False),
        sa.Column("payload", jsonb_type, server_default=sa.text("'{}'::jsonb"), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("channel IN ('email', 'whatsapp', 'sms')", name="ck_notifications_log_channel"),
    )
    op.create_index("ix_notifications_log_order_id", "notifications_log", ["order_id"])
    op.create_index("ix_notifications_log_channel", "notifications_log", ["channel"])


def downgrade() -> None:
    op.drop_table("notifications_log")
    op.drop_table("referrals")

    op.drop_constraint("ck_payments_status", "payments", type_="check")
    op.drop_constraint("ck_payments_amount_nonnegative", "payments", type_="check")
    op.drop_column("payments", "raw_payload")
    op.drop_column("payments", "amount_paise")
    op.drop_column("payments", "razorpay_signature")

    op.drop_index("ix_orders_user_status", table_name="orders")
    op.drop_index("ix_orders_coupon_id", table_name="orders")
    op.drop_index("ix_orders_box_id", table_name="orders")
    op.drop_index("ix_orders_guest_token", table_name="orders")
    op.drop_constraint("ck_orders_status", "orders", type_="check")
    op.drop_constraint("ck_orders_gst_nonnegative", "orders", type_="check")
    op.drop_column("orders", "courier")
    op.drop_column("orders", "tracking_id")
    op.drop_column("orders", "coupon_id")
    op.drop_column("orders", "gst_paise")
    op.drop_column("orders", "box_id")
    op.drop_column("orders", "guest_phone")
    op.drop_column("orders", "guest_email")
    op.drop_column("orders", "guest_token")

    op.drop_table("coupons")
    op.drop_table("drop_items")
    op.drop_table("drops")
    op.drop_table("box_votes")
    op.drop_table("box_collaborators")

    op.drop_column("box_items", "added_by")
    op.drop_index("ix_boxes_invite_token", table_name="boxes")
    op.drop_index("ix_boxes_status", table_name="boxes")
    op.drop_constraint("ck_boxes_status", "boxes", type_="check")
    op.drop_column("boxes", "invite_token")
    op.drop_column("boxes", "status")
    op.drop_column("boxes", "name")

    op.drop_index("ix_products_deleted_at", table_name="products")
    op.drop_constraint("ck_products_gst_rate_range", "products", type_="check")
    op.drop_column("products", "deleted_at")
    op.drop_column("products", "is_popular")
    op.drop_column("products", "tags")
    op.drop_column("products", "space_anchors")
    op.drop_column("products", "sprite_url")
    op.drop_column("products", "gst_rate")
    op.drop_column("products", "description")

    op.drop_table("vibes")

    op.drop_column("addresses", "room_no")
    op.drop_column("addresses", "hostel_block")

    op.drop_index("ix_profiles_referred_by", table_name="profiles")
    op.drop_index("ix_profiles_referral_code", table_name="profiles")
    op.drop_column("profiles", "referred_by")
    op.drop_column("profiles", "referral_code")
    op.drop_column("profiles", "college")
    op.drop_constraint("ck_profiles_role", "profiles", type_="check")
    op.create_check_constraint(
        "ck_profiles_role",
        "profiles",
        "role IN ('customer', 'staff', 'manager', 'owner')",
    )
