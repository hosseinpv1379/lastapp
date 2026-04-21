"""سرویس سفارش‌ها و فرایند تأمین اکانت."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.exceptions import NotFoundError, PanelAPIError, ValidationError
from bot.domain.enums import AccountStatus, OrderStatus, PaymentMethod
from bot.domain.models.account import VpnAccount
from bot.domain.models.order import Order
from bot.domain.models.package import Package
from bot.domain.models.server import Inbound, Server
from bot.domain.models.user import User
from bot.repositories.account_repo import AccountRepository
from bot.repositories.order_repo import OrderRepository
from bot.repositories.package_repo import PackageRepository
from bot.repositories.server_repo import InboundRepository, ServerRepository
from bot.services.panel_service import PanelService
from bot.services.user_service import UserService


class OrderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.orders = OrderRepository(session)
        self.accounts = AccountRepository(session)
        self.packages = PackageRepository(session)
        self.servers = ServerRepository(session)
        self.inbounds = InboundRepository(session)
        self.panel = PanelService(session)
        self.users = UserService(session)

    # ───────── sync helpers ─────────
    async def create_order(
        self,
        user: User,
        package: Package,
        server: Server,
        inbound: Inbound,
    ) -> Order:
        if not package.is_active:
            raise ValidationError("این بسته در حال حاضر فعال نیست.")
        price = package.reseller_price if (package.reseller_price and user.role.value == "reseller") else package.price
        return await self.orders.create(
            user_id=user.id,
            package_id=package.id,
            server_id=server.id,
            inbound_id=inbound.id,
            status=OrderStatus.PENDING,
            amount_paid=Decimal(str(price)),
        )

    async def mark_paid(
        self, order: Order, method: PaymentMethod, payment_ref: str | None = None
    ) -> Order:
        order.status = OrderStatus.PAID
        order.payment_method = method
        order.payment_ref = payment_ref
        order.paid_at = datetime.now(timezone.utc)
        await self.session.flush()
        return order

    async def cancel(self, order: Order, reason: str | None = None) -> Order:
        order.status = OrderStatus.CANCELLED
        await self.session.flush()
        logger.info(f"سفارش #{order.id} لغو شد: {reason}")
        return order

    # ───────── provisioning ─────────
    async def provision(self, order: Order) -> VpnAccount:
        """ساخت اکانت VPN بر اساس سفارش پرداخت‌شده."""
        if order.status not in (OrderStatus.PAID, OrderStatus.PROCESSING):
            raise ValidationError("سفارش هنوز پرداخت نشده است.")

        order.status = OrderStatus.PROCESSING
        await self.session.flush()

        package = await self.packages.get(order.package_id)
        server = await self.servers.get(order.server_id) if order.server_id else None
        inbound = await self.inbounds.get(order.inbound_id) if order.inbound_id else None
        if not (package and server and inbound):
            raise NotFoundError("اطلاعات سفارش ناقص است.")

        email = f"u{order.user_id}_o{order.id}_{int(datetime.utcnow().timestamp())}"
        try:
            cfg = await self.panel.provision_client(
                server=server,
                inbound_panel_id=inbound.inbound_id,
                email=email,
                traffic_gb=float(package.traffic_gb),
                duration_days=package.duration_days,
                telegram_id=order.user_id,
            )
        except PanelAPIError:
            order.status = OrderStatus.FAILED
            await self.session.flush()
            raise

        expire_at = None
        if cfg.expiry_time > 0:
            expire_at = datetime.fromtimestamp(cfg.expiry_time / 1000, tz=timezone.utc)

        account = await self.accounts.create(
            order_id=order.id,
            user_id=order.user_id,
            server_id=server.id,
            inbound_id=inbound.id,
            client_uuid=cfg.id,
            email=cfg.email,
            traffic_gb=package.traffic_gb,
            expire_at=expire_at,
            status=AccountStatus.ACTIVE,
            config_link=self._build_config_link(server, inbound, cfg),
            sub_link=None,
            remark=package.name,
        )
        order.status = OrderStatus.ACTIVE
        order.processed_at = datetime.now(timezone.utc)
        server.current_clients = (server.current_clients or 0) + 1
        await self.session.flush()
        logger.success(f"✅ اکانت #{account.id} برای سفارش #{order.id} ساخته شد")
        return account

    # ───────── utility ─────────
    @staticmethod
    def _build_config_link(server: Server, inbound: Inbound, cfg) -> str:
        """ساخت لینک ساده (در نسخهٔ واقعی می‌توان لینک v2ray کامل ساخت)."""
        # این صرفاً یک placeholder است؛ با stream settings واقعی جایگزین شود.
        return (
            f"{inbound.protocol}://{cfg.id}@{server.host}:{inbound.port}"
            f"?type={inbound.network or 'tcp'}&security={inbound.security or 'none'}"
            f"#{cfg.email}"
        )

    async def renew(self, account: VpnAccount, package: Package) -> VpnAccount:
        server = await self.servers.get(account.server_id)
        inbound = await self.inbounds.get(account.inbound_id)
        if not (server and inbound):
            raise NotFoundError("سرور یا اینباند حذف شده است.")
        ok = await self.panel.extend_expiry(
            server, inbound.inbound_id, account.client_uuid, package.duration_days
        )
        if not ok:
            raise PanelAPIError("تمدید اکانت در پنل ناموفق بود")
        base = account.expire_at or datetime.now(timezone.utc)
        if base < datetime.now(timezone.utc):
            base = datetime.now(timezone.utc)
        account.expire_at = base + timedelta(days=package.duration_days)
        account.status = AccountStatus.ACTIVE
        await self.session.flush()
        return account
