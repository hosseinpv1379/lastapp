"""Repository سفارش‌ها."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import desc, func, select

from bot.domain.enums import OrderStatus
from bot.domain.models.order import Order
from bot.repositories.base import BaseRepository


class OrderRepository(BaseRepository[Order]):
    model = Order

    async def list_for_user(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> list[Order]:
        stmt = (
            select(Order)
            .where(Order.user_id == user_id)
            .order_by(desc(Order.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_status(
        self, status: OrderStatus, limit: int = 50, offset: int = 0
    ) -> list[Order]:
        stmt = (
            select(Order)
            .where(Order.status == status)
            .order_by(desc(Order.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def revenue_since(self, since: datetime) -> Decimal:
        stmt = select(func.coalesce(func.sum(Order.amount_paid), 0)).where(
            Order.status.in_([OrderStatus.PAID, OrderStatus.ACTIVE]),
            Order.paid_at.is_not(None),
            Order.paid_at >= since,
        )
        result = await self.session.execute(stmt)
        return Decimal(str(result.scalar_one()))

    async def revenue_window(self, days: int) -> Decimal:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        return await self.revenue_since(since)

    async def top_packages(self, limit: int = 5) -> list[tuple[int, int]]:
        """[(package_id, count), ...] ."""
        stmt = (
            select(Order.package_id, func.count(Order.id).label("cnt"))
            .where(Order.status.in_([OrderStatus.PAID, OrderStatus.ACTIVE]))
            .group_by(Order.package_id)
            .order_by(desc("cnt"))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return [(row.package_id, row.cnt) for row in result.all()]
