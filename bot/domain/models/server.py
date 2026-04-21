"""مدل‌های سرور و Inbound."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from bot.core.database import Base
from bot.domain.models._mixins import TimestampMixin

if TYPE_CHECKING:
    pass


class Server(Base, TimestampMixin):
    __tablename__ = "servers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    password_enc: Mapped[str] = mapped_column(String(512), nullable=False)  # Fernet
    panel_path: Mapped[str] = mapped_column(String(128), default="/", nullable=False)
    use_https: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    max_clients: Mapped[int] = mapped_column(Integer, default=500, nullable=False)
    current_clients: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    location: Mapped[str | None] = mapped_column(String(64), nullable=True)
    flag_emoji: Mapped[str | None] = mapped_column(String(8), nullable=True)

    inbounds: Mapped[list["Inbound"]] = relationship(
        back_populates="server", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Server {self.name} {self.host}:{self.port}>"


class Inbound(Base):
    __tablename__ = "inbounds"
    __table_args__ = (
        UniqueConstraint("server_id", "inbound_id", name="uq_inbound_server_panel"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    server_id: Mapped[int] = mapped_column(
        ForeignKey("servers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    inbound_id: Mapped[int] = mapped_column(Integer, nullable=False)  # id از داخل پنل

    tag: Mapped[str | None] = mapped_column(String(128), nullable=True)
    protocol: Mapped[str] = mapped_column(String(32), nullable=False)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    network: Mapped[str | None] = mapped_column(String(32), nullable=True)
    security: Mapped[str | None] = mapped_column(String(32), nullable=True)
    remark: Mapped[str | None] = mapped_column(String(255), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    total_gb: Mapped[float] = mapped_column(default=0.0, nullable=False)
    expiry_time: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    client_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    server: Mapped[Server] = relationship(back_populates="inbounds")

    def __repr__(self) -> str:
        return f"<Inbound {self.protocol}:{self.port} srv={self.server_id}>"
