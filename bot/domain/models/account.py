"""مدل اکانت VPN (Client در پنل 3x-ui)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.core.database import Base
from bot.domain.enums import AccountStatus, enum_values_callable
from bot.domain.models._mixins import TimestampMixin

if TYPE_CHECKING:
    from bot.domain.models.order import Order


class VpnAccount(Base, TimestampMixin):
    __tablename__ = "vpn_accounts"
    __table_args__ = (UniqueConstraint("inbound_id", "email", name="uq_account_inbound_email"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int | None] = mapped_column(
        ForeignKey("orders.id", ondelete="SET NULL"), unique=True, nullable=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id", ondelete="RESTRICT"), nullable=False
    )
    inbound_id: Mapped[int] = mapped_column(
        ForeignKey("inbounds.id", ondelete="RESTRICT"), nullable=False
    )

    client_uuid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(128), nullable=False)
    remark: Mapped[str | None] = mapped_column(String(128), nullable=True)

    traffic_gb: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0, nullable=False)
    used_upload_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    used_download_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    expire_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    status: Mapped[AccountStatus] = mapped_column(
        SAEnum(
            AccountStatus,
            name="account_status",
            values_callable=enum_values_callable(AccountStatus),
            native_enum=True,
            validate_strings=True,
        ),
        default=AccountStatus.ACTIVE,
        nullable=False,
        index=True,
    )

    sub_link: Mapped[str | None] = mapped_column(String(512), nullable=True)
    config_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    qrcode_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    order: Mapped["Order | None"] = relationship(back_populates="account")
