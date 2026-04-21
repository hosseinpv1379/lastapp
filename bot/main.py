"""نقطه ورود ربات."""

from __future__ import annotations

import asyncio
import signal
import sys

from loguru import logger
from telegram import Update
from telegram.ext import (
    Application,
    ApplicationBuilder,
    ContextTypes,
)

from bot.core.config import get_settings
from bot.core.database import db
from bot.core.health import start_health_server
from bot.core.redis_client import redis_client
from bot.handlers.admin import register_admin_handlers
from bot.handlers.user import register_user_handlers
from bot.services.scheduler_service import SchedulerService


def _setup_logging() -> None:
    settings = get_settings()
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level:<8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> — <level>{message}</level>",
    )
    logger.add(
        "logs/bot_{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="14 days",
        level=settings.log_level,
        enqueue=True,
    )


def _setup_sentry() -> None:
    dsn = get_settings().sentry_dsn
    if not dsn:
        return
    import sentry_sdk

    sentry_sdk.init(dsn=dsn, traces_sample_rate=0.1)
    logger.info("🛰 Sentry فعال شد")


async def _error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    err = context.error
    # PermissionDeniedError از قبل به کاربر پیام داده — فقط لاگ سبک
    from bot.core.exceptions import PermissionDeniedError

    if isinstance(err, PermissionDeniedError):
        user_id = (
            update.effective_user.id
            if isinstance(update, Update) and update.effective_user
            else "-"
        )
        logger.info(f"⛔️ دسترسی رد شد برای {user_id}")
        return

    logger.opt(exception=err).error(f"❌ خطای ناگرفته‌شده: {err!r}")
    try:
        if isinstance(update, Update) and update.effective_message:
            await update.effective_message.reply_text(
                "❌ خطایی رخ داد. تیم پشتیبانی مطلع شد."
            )
    except Exception:  # noqa: BLE001
        pass


async def _post_init(app: Application) -> None:
    settings = get_settings()
    db.init()
    redis_client.init()

    # health endpoint
    runner = await start_health_server(settings.healthcheck_port)
    app.bot_data["health_runner"] = runner

    # scheduler
    scheduler = SchedulerService(app.bot)
    scheduler.start()
    app.bot_data["scheduler"] = scheduler


async def _post_shutdown(app: Application) -> None:
    scheduler: SchedulerService | None = app.bot_data.get("scheduler")
    if scheduler:
        scheduler.shutdown()
    runner = app.bot_data.get("health_runner")
    if runner is not None:
        await runner.cleanup()
    await redis_client.close()
    await db.close()
    logger.info("👋 خاموشی تمیز انجام شد")


def build_app() -> Application:
    settings = get_settings()
    app = (
        ApplicationBuilder()
        .token(settings.bot_token.get_secret_value())
        .concurrent_updates(True)
        .post_init(_post_init)
        .post_shutdown(_post_shutdown)
        .build()
    )
    register_user_handlers(app)
    register_admin_handlers(app)

    app.add_error_handler(_error_handler)
    return app


def main() -> None:
    _setup_logging()
    _setup_sentry()
    settings = get_settings()
    if not settings.superadmin_ids:
        logger.warning(
            "⚠️ SUPERADMIN_IDS خالی است! برای دسترسی به /admin، "
            "تلگرام ID خود را در .env تنظیم کنید (دستور /myid را در ربات بزنید)."
        )
    else:
        logger.info(f"👑 SUPERADMIN_IDS: {settings.superadmin_ids}")

    app = build_app()

    logger.info("🚀 ربات شروع به کار کرد")
    app.run_polling(
        allowed_updates=["message", "callback_query"],
        stop_signals=(signal.SIGINT, signal.SIGTERM),
        close_loop=False,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Interrupted")
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Fatal: {e}")
        sys.exit(1)

    _ = asyncio  # avoid unused import warning
