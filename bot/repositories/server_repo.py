"""Repository های مربوط به سرور و Inbound."""

from __future__ import annotations

from sqlalchemy import select

from bot.domain.models.server import Inbound, Server
from bot.repositories.base import BaseRepository


class ServerRepository(BaseRepository[Server]):
    model = Server

    async def list_active(self) -> list[Server]:
        stmt = select(Server).where(Server.is_active.is_(True)).order_by(Server.name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_name(self, name: str) -> Server | None:
        return await self.find_one(name=name)


class InboundRepository(BaseRepository[Inbound]):
    model = Inbound

    async def list_for_server(self, server_id: int, active_only: bool = False) -> list[Inbound]:
        stmt = select(Inbound).where(Inbound.server_id == server_id)
        if active_only:
            stmt = stmt.where(Inbound.is_active.is_(True))
        result = await self.session.execute(stmt.order_by(Inbound.port))
        return list(result.scalars().all())

    async def get_by_panel_id(self, server_id: int, panel_inbound_id: int) -> Inbound | None:
        return await self.find_one(server_id=server_id, inbound_id=panel_inbound_id)

    async def upsert_from_panel(
        self,
        server_id: int,
        panel_inbound_id: int,
        data: dict[str, object],
    ) -> Inbound:
        obj = await self.get_by_panel_id(server_id, panel_inbound_id)
        if obj is None:
            return await self.create(server_id=server_id, inbound_id=panel_inbound_id, **data)
        for k, v in data.items():
            setattr(obj, k, v)
        await self.session.flush()
        return obj
