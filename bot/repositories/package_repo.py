"""Repository بسته‌ها."""

from __future__ import annotations

from sqlalchemy import select

from bot.domain.models.package import Package
from bot.repositories.base import BaseRepository


class PackageRepository(BaseRepository[Package]):
    model = Package

    async def list_active(self) -> list[Package]:
        stmt = (
            select(Package)
            .where(Package.is_active.is_(True))
            .order_by(Package.display_order, Package.price)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all_sorted(self) -> list[Package]:
        stmt = select(Package).order_by(Package.display_order, Package.price)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
