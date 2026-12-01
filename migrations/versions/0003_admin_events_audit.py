"""Add manager role, admin audit log, and order events.

Revision ID: 0003_admin_events_audit
Revises: 0002_stock_reservations
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_admin_events_audit"
down_revision = "0002_stock_reservations"
branch_labels = None
depends_on = None

uuid_type = postgresql.UUID(as_uuid=True)
jsonb_type = postgresql.JSONB(astext_type=sa.Text())
timestamp_type = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.drop_constraint("ck_profiles_role", "profiles", type_="check")
    op.create_check_constraint(
        "ck_profiles_role",
        "profiles",
        "role IN ('customer', 'staff', 'manager', 'owner')",
    )
    op.add_column(
        "stock_movements",
        sa.Column("note", sa.String(1000), nullable=True),
    )
    op.create_table(
        "order_events",
        sa.Column(
            "id",
            uuid_type,
            server_default=sa.text("gen_random_uuid()"),
            primary_key=True,
        ),
        sa.Column(
            "order_id",
            uuid_type,
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("type", sa.String(64), nullable=False),
        sa.Column("data", jsonb_type, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column(
            "user_id",
            uuid_type,
            sa.ForeignKey("profiles.id", ondelete="SET NULL"),
        ),
        sa.Column("created_at", timestamp_type, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", timestamp_type, server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_order_events_order_id", "order_events", ["order_id"])
    op.create_index("ix_order_events_type", "order_events", ["type"])
    op.create_index("ix_order_events_user_id", "order_events", ["user_id"])

    op.create_table(
        "admin_audit_logs",
        sa.Column(
            "id",
            uuid_type,
            server_default=sa.text("gen_random_uuid()"),
            primary_key=True,
        ),
        sa.Column(
            "actor_id",
            uuid_type,
            sa.ForeignKey("profiles.id", ondelete="SET NULL"),
        ),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(80), nullable=False),
        sa.Column("resource_id", sa.String(100)),
        sa.Column("before_state", jsonb_type),
        sa.Column("after_state", jsonb_type),
        sa.Column("ip_address", sa.String(45)),
        sa.Column("created_at", timestamp_type, server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", timestamp_type, server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_admin_audit_logs_actor_id", "admin_audit_logs", ["actor_id"])
    op.create_index("ix_admin_audit_logs_action", "admin_audit_logs", ["action"])
    op.create_index("ix_admin_audit_logs_resource_type", "admin_audit_logs", ["resource_type"])
    op.create_index("ix_admin_audit_logs_resource_id", "admin_audit_logs", ["resource_id"])


def downgrade() -> None:
    op.drop_table("admin_audit_logs")
    op.drop_table("order_events")
    op.drop_column("stock_movements", "note")
    op.drop_constraint("ck_profiles_role", "profiles", type_="check")
    op.create_check_constraint(
        "ck_profiles_role",
        "profiles",
        "role IN ('customer', 'staff', 'owner')",
    )
