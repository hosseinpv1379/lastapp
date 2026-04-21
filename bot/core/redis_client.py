"""کلاینت async Redis برای FSM، کش و rate-limit."""

from __future__ import annotations

from typing import Any

import redis.asyncio as redis
from loguru import logger

from bot.core.config import get_settings


class RedisClient:
    """مدیر اتصال Redis به صورت singleton."""

    def __init__(self) -> None:
        self._pool: redis.ConnectionPool | None = None
        self._client: redis.Redis | None = None

    def init(self) -> None:
        settings = get_settings()
        self._pool = redis.ConnectionPool.from_url(
            settings.redis_url,
            decode_responses=True,
            max_connections=50,
        )
        self._client = redis.Redis(connection_pool=self._pool)
        logger.info("✅ کانکشن‌پول Redis آماده شد")

    async def close(self) -> None:
        if self._client:
            await self._client.close()
        if self._pool:
            await self._pool.disconnect()
            logger.info("🔒 کانکشن Redis بسته شد")

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            raise RuntimeError("Redis هنوز راه‌اندازی نشده است")
        return self._client

    # ───── Convenience helpers ─────
    async def set_json(self, key: str, value: dict[str, Any], ttl: int | None = None) -> None:
        import json

        await self.client.set(key, json.dumps(value, default=str), ex=ttl)

    async def get_json(self, key: str) -> dict[str, Any] | None:
        import json

        data = await self.client.get(key)
        return json.loads(data) if data else None

    async def delete(self, *keys: str) -> None:
        if keys:
            await self.client.delete(*keys)

    async def incr_with_ttl(self, key: str, ttl: int) -> int:
        """افزایش مقدار کلید با تضمین تنظیم TTL در اولین صدا."""
        pipe = self.client.pipeline()
        pipe.incr(key)
        pipe.expire(key, ttl)
        result = await pipe.execute()
        return int(result[0])


redis_client = RedisClient()
