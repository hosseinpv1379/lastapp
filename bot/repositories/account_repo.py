"""Repository اکانت‌های VPN."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import desc, select

from bot.domain.enums import AccountStatus
from bot.domain.models.account import VpnAccount
from bot.repositories.base import BaseRepository


class AccountRepository(BaseRepository[VpnAccount]):
    model = VpnAccount

    async def list_for_user(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> list[VpnAccount]:
        stmt = (
            select(VpnAccount)
            .where(VpnAccount.user_id == user_id)
            .order_by(desc(VpnAccount.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_active_for_user(self, user_id: int) -> list[VpnAccount]:
        return await self.find_by(user_id=user_id, status=AccountStatus.ACTIVE)

    async def count_active(self) -> int:
        return await self.count(status=AccountStatus.ACTIVE)

    async def get_by_uuid(self, uuid: str) -> VpnAccount | None:
        return await self.find_one(client_uuid=uuid)

    async def expiring_within(self, days: int) -> list[VpnAccount]:
        now = datetime.now(timezone.utc)
        cutoff = now + timedelta(days=days)
        stmt = (
            select(VpnAccount)
            .where(
                VpnAccount.status == AccountStatus.ACTIVE,
                VpnAccount.expire_at.is_not(None),
                VpnAccount.expire_at <= cutoff,
                VpnAccount.expire_at > now,
            )
            .order_by(VpnAccount.expire_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def clients_per_server(self) -> list[tuple[int, int]]:
        from sqlalchemy import func

        stmt = (
            select(VpnAccount.server_id, func.count(VpnAccount.id))
            .where(VpnAccount.status == AccountStatus.ACTIVE)
            .group_by(VpnAccount.server_id)
        )
        result = await self.session.execute(stmt)
        return [(row[0], row[1]) for row in result.all()]
