"""مدل سفارش."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.core.database import Base
from bot.domain.enums import OrderStatus, PaymentMethod, enum_values_callable
from bot.domain.models._mixins import TimestampMixin

if TYPE_CHECKING:
    from bot.domain.models.account import VpnAccount
    from bot.domain.models.package import Package
    from bot.domain.models.server import Inbound, Server
    from bot.domain.models.user import User


class Order(Base, TimestampMixin):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    package_id: Mapped[int] = mapped_column(
        ForeignKey("packages.id", ondelete="RESTRICT"), nullable=False
    )
    server_id: Mapped[int | None] = mapped_column(
        ForeignKey("servers.id", ondelete="SET NULL"), nullable=True
    )
    inbound_id: Mapped[int | None] = mapped_column(
        ForeignKey("inbounds.id", ondelete="SET NULL"), nullable=True
    )

    status: Mapped[OrderStatus] = mapped_column(
        SAEnum(
            OrderStatus,
            name="order_status",
            values_callable=enum_values_callable(OrderStatus),
            native_enum=True,
            validate_strings=True,
        ),
        default=OrderStatus.PENDING,
        nullable=False,
        index=True,
    )
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    payment_method: Mapped[PaymentMethod | None] = mapped_column(
        SAEnum(
            PaymentMethod,
            name="payment_method",
            values_callable=enum_values_callable(PaymentMethod),
            native_enum=True,
            validate_strings=True,
        ),
        nullable=True,
    )
    payment_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)

    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="orders")
    package: Mapped["Package"] = relationship()
    server: Mapped["Server | None"] = relationship()
    inbound: Mapped["Inbound | None"] = relationship()
    account: Mapped["VpnAccount | None"] = relationship(
        back_populates="order", uselist=False, cascade="all, delete-orphan"
    )
