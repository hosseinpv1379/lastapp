"""initial schema (MySQL)

Revision ID: 20260421_0001
Revises:
Create Date: 2026-04-21

"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260421_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# ENUM های دامنه (در MySQL به صورت inline ENUM تولید می‌شوند)
USER_ROLE = sa.Enum("user", "reseller", "admin", "superadmin", name="user_role")
ORDER_STATUS = sa.Enum(
    "pending", "paid", "processing", "active", "failed", "cancelled", name="order_status"
)
ACCOUNT_STATUS = sa.Enum(
    "active", "expired", "suspended", "deleted", name="account_status"
)
PAYMENT_METHOD = sa.Enum("wallet", "card", "crypto", "admin", name="payment_method")
TRANSACTION_TYPE = sa.Enum(
    "deposit", "purchase", "refund", "admin_adjust", "referral", name="transaction_type"
)

NOW = sa.text("CURRENT_TIMESTAMP")
NOW_ON_UPDATE = sa.text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("telegram_id", sa.BigInteger(), nullable=False, unique=True, index=True),
        sa.Column("username", sa.String(64)),
        sa.Column("full_name", sa.String(128)),
        sa.Column("role", USER_ROLE, nullable=False, server_default="user"),
        sa.Column("wallet_balance", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("referral_code", sa.String(16), nullable=False, unique=True, index=True),
        sa.Column("referred_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("is_banned", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_active_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=NOW_ON_UPDATE,
        ),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "servers",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(64), nullable=False, unique=True),
        sa.Column("host", sa.String(255), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(64), nullable=False),
        sa.Column("password_enc", sa.String(512), nullable=False),
        sa.Column("panel_path", sa.String(128), nullable=False, server_default="/"),
        sa.Column("use_https", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("1"), index=True
        ),
        sa.Column("max_clients", sa.Integer(), nullable=False, server_default="500"),
        sa.Column("current_clients", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("location", sa.String(64)),
        sa.Column("flag_emoji", sa.String(8)),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=NOW_ON_UPDATE),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "inbounds",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "server_id",
            sa.Integer(),
            sa.ForeignKey("servers.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("inbound_id", sa.Integer(), nullable=False),
        sa.Column("tag", sa.String(128)),
        sa.Column("protocol", sa.String(32), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("network", sa.String(32)),
        sa.Column("security", sa.String(32)),
        sa.Column("remark", sa.String(255)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("total_gb", sa.Float(), nullable=False, server_default="0"),
        sa.Column("expiry_time", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("client_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("synced_at", sa.DateTime()),
        sa.UniqueConstraint("server_id", "inbound_id", name="uq_inbound_server_panel"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "packages",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("description", sa.String(255)),
        sa.Column("traffic_gb", sa.Numeric(10, 2), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(14, 2), nullable=False),
        sa.Column("reseller_price", sa.Numeric(14, 2)),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("1"), index=True
        ),
        # MySQL 5.7+ از نوع JSON پشتیبانی می‌کند؛ پیش‌فرض در سطح اپ ست می‌شود.
        sa.Column("allowed_inbound_protocols", sa.JSON(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=NOW_ON_UPDATE),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "package_id",
            sa.Integer(),
            sa.ForeignKey("packages.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "server_id", sa.Integer(), sa.ForeignKey("servers.id", ondelete="SET NULL")
        ),
        sa.Column(
            "inbound_id", sa.Integer(), sa.ForeignKey("inbounds.id", ondelete="SET NULL")
        ),
        sa.Column(
            "status",
            ORDER_STATUS,
            nullable=False,
            server_default="pending",
            index=True,
        ),
        sa.Column("amount_paid", sa.Numeric(14, 2), nullable=False),
        sa.Column("payment_method", PAYMENT_METHOD),
        sa.Column("payment_ref", sa.String(128)),
        sa.Column("paid_at", sa.DateTime()),
        sa.Column("processed_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=NOW_ON_UPDATE),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "vpn_accounts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "order_id",
            sa.Integer(),
            sa.ForeignKey("orders.id", ondelete="SET NULL"),
            unique=True,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "server_id",
            sa.Integer(),
            sa.ForeignKey("servers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "inbound_id",
            sa.Integer(),
            sa.ForeignKey("inbounds.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("client_uuid", sa.String(64), nullable=False, unique=True, index=True),
        sa.Column("email", sa.String(128), nullable=False),
        sa.Column("remark", sa.String(128)),
        sa.Column("traffic_gb", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("used_upload_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("used_download_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("expire_at", sa.DateTime()),
        sa.Column(
            "status",
            ACCOUNT_STATUS,
            nullable=False,
            server_default="active",
            index=True,
        ),
        sa.Column("sub_link", sa.String(512)),
        sa.Column("config_link", sa.Text()),
        sa.Column("qrcode_data", sa.Text()),
        sa.Column("last_synced_at", sa.DateTime()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=NOW_ON_UPDATE),
        sa.UniqueConstraint("inbound_id", "email", name="uq_account_inbound_email"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "wallet_transactions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("type", TRANSACTION_TYPE, nullable=False),
        sa.Column("description", sa.String(255)),
        sa.Column("ref_id", sa.String(128)),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=NOW),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_wallet_tx_user_created",
        "wallet_transactions",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_wallet_tx_user_created", table_name="wallet_transactions")
    op.drop_table("wallet_transactions")
    op.drop_table("vpn_accounts")
    op.drop_table("orders")
    op.drop_table("packages")
    op.drop_table("inbounds")
    op.drop_table("servers")
    op.drop_table("users")
    # در MySQL ENUM ها inline هستند و نیازی به drop type جداگانه نیست.
