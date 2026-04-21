"""HTTP endpoint سلامت برای Docker healthcheck."""

from __future__ import annotations

from aiohttp import web
from loguru import logger

from bot.core.database import db
from bot.core.redis_client import redis_client


async def _health(_: web.Request) -> web.Response:
    checks: dict[str, str] = {"bot": "ok"}
    try:
        async with db.session() as session:
            await session.execute(__import__("sqlalchemy").text("SELECT 1"))
        checks["db"] = "ok"
    except Exception as e:  # noqa: BLE001
        checks["db"] = f"fail: {e}"
    try:
        pong = await redis_client.client.ping()
        checks["redis"] = "ok" if pong else "fail"
    except Exception as e:  # noqa: BLE001
        checks["redis"] = f"fail: {e}"

    status = 200 if all(v == "ok" for v in checks.values()) else 503
    return web.json_response(checks, status=status)


async def start_health_server(port: int) -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/health", _health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"❤️ Healthcheck endpoint on :{port}/health")
    return runner
