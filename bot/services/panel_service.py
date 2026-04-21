"""سرویس پنل: ساخت XUIClient برای هر سرور + عملیات سطح دامنه."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from bot.api.xui_client import XUIClient
from bot.core.exceptions import PanelAPIError
from bot.core.security import decrypt, encrypt
from bot.domain.models.server import Server
from bot.domain.schemas.account import ClientConfig
from bot.repositories.server_repo import InboundRepository, ServerRepository


class PanelService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.servers = ServerRepository(session)
        self.inbounds = InboundRepository(session)

    # ───────── factory ─────────
    def build_client(self, server: Server) -> XUIClient:
        return XUIClient(
            host=server.host,
            port=server.port,
            username=server.username,
            password=decrypt(server.password_enc),
            path=server.panel_path,
            use_https=server.use_https,
            server_id=server.id,
        )

    # ───────── server CRUD ─────────
    async def create_server(
        self,
        name: str,
        host: str,
        port: int,
        username: str,
        password: str,
        panel_path: str,
        use_https: bool,
        location: str | None = None,
        flag_emoji: str | None = None,
    ) -> Server:
        return await self.servers.create(
            name=name,
            host=host,
            port=port,
            username=username,
            password_enc=encrypt(password),
            panel_path=panel_path,
            use_https=use_https,
            location=location,
            flag_emoji=flag_emoji,
        )

    async def update_server_password(self, server: Server, password: str) -> Server:
        server.password_enc = encrypt(password)
        await self.session.flush()
        return server

    async def test_connection(self, server: Server) -> tuple[bool, float | None, str | None]:
        """پینگ پنل: (success, latency_ms, error)."""
        client = self.build_client(server)
        start = time.monotonic()
        try:
            ok = await client.ping()
            latency = (time.monotonic() - start) * 1000
            return ok, round(latency, 1), None
        except Exception as e:  # noqa: BLE001
            return False, None, str(e)
        finally:
            await client.close()

    # ───────── inbound sync ─────────
    async def sync_inbounds(self, server: Server) -> int:
        """واکشی تمام inbounds پنل → ذخیره در DB. بازگشت تعداد سنک‌شده."""
        client = self.build_client(server)
        try:
            items = await client.get_inbounds()
        finally:
            await client.close()

        now = datetime.now(timezone.utc)
        for item in items:
            await self.inbounds.upsert_from_panel(
                server_id=server.id,
                panel_inbound_id=item.id,
                data={
                    "tag": item.tag,
                    "protocol": item.protocol,
                    "port": item.port,
                    "remark": item.remark,
                    "is_active": item.enable,
                    "total_gb": round((item.total or 0) / (1024**3), 2),
                    "expiry_time": item.expiry_time,
                    "synced_at": now,
                },
            )
        logger.info(f"↺ سنک inbound های سرور {server.name}: {len(items)} مورد")
        return len(items)

    # ───────── client provisioning ─────────
    async def provision_client(
        self,
        server: Server,
        inbound_panel_id: int,
        email: str,
        traffic_gb: float,
        duration_days: int,
        telegram_id: int | None = None,
    ) -> ClientConfig:
        """ساخت یک client در پنل و برگرداندن کانفیگ نهایی."""
        client = self.build_client(server)
        try:
            total_bytes = int(traffic_gb * (1024**3)) if traffic_gb > 0 else 0
            expiry_ms = 0
            if duration_days > 0:
                expiry = datetime.now(timezone.utc) + timedelta(days=duration_days)
                expiry_ms = int(expiry.timestamp() * 1000)

            cfg = ClientConfig(
                id=XUIClient.new_client_uuid(),
                email=email,
                total_gb=total_bytes,
                expiry_time=expiry_ms,
                enable=True,
                tg_id=str(telegram_id or ""),
                sub_id=email,
            )
            ok = await client.add_client(inbound_panel_id, cfg)
            if not ok:
                raise PanelAPIError("ساخت کلاینت در پنل ناموفق بود")
            return cfg
        finally:
            await client.close()

    async def delete_client(self, server: Server, inbound_panel_id: int, uuid: str) -> bool:
        client = self.build_client(server)
        try:
            return await client.delete_client(inbound_panel_id, uuid)
        finally:
            await client.close()

    async def reset_traffic(self, server: Server, inbound_panel_id: int, email: str) -> bool:
        client = self.build_client(server)
        try:
            return await client.reset_client_traffic(inbound_panel_id, email)
        finally:
            await client.close()

    async def extend_expiry(
        self, server: Server, inbound_panel_id: int, uuid: str, extra_days: int
    ) -> bool:
        client = self.build_client(server)
        try:
            traffics = await client.get_client_traffics_by_id(uuid)
            base_ms = traffics[0].expiry_time if traffics else 0
            now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
            base_ms = max(base_ms, now_ms)
            new_ms = base_ms + extra_days * 86400 * 1000
            return await client.set_client_expiry(inbound_panel_id, uuid, new_ms)
        finally:
            await client.close()
