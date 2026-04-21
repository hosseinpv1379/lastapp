"""Scheduler تمیز با APScheduler برای تسک‌های دوره‌ای."""

from __future__ import annotations

from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger
from telegram import Bot

from bot.core.database import db
from bot.domain.enums import AccountStatus
from bot.repositories.account_repo import AccountRepository
from bot.services.notification_service import NotificationService


class SchedulerService:
    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.scheduler = AsyncIOScheduler(timezone="UTC")

    def start(self) -> None:
        self.scheduler.add_job(self.check_expiring, "interval", hours=6, id="expiring")
        self.scheduler.add_job(self.mark_expired, "interval", hours=1, id="mark_expired")
        self.scheduler.start()
        logger.info("⏰ Scheduler راه‌اندازی شد")

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    async def check_expiring(self) -> None:
        """اعلام به کاربرانی که ۳ روز تا انقضای اکانتشان مانده."""
        notifier = NotificationService(self.bot)
        async with db.session() as session:
            accounts = await AccountRepository(session).expiring_within(3)
            # گرفتن telegram_id کاربر هر اکانت
            from bot.repositories.user_repo import UserRepository

            user_repo = UserRepository(session)
            for acc in accounts:
                user = await user_repo.get(acc.user_id)
                if user:
                    days = max(0, (acc.expire_at - datetime.now(timezone.utc)).days)
                    await notifier.send(
                        user.telegram_id,
                        f"⏰ سرویس شما (#{acc.id}) {days} روز دیگر منقضی می‌شود.",
                    )

    async def mark_expired(self) -> None:
        """علامت‌گذاری اکانت‌هایی که تاریخ انقضا گذشته‌اند."""
        from sqlalchemy import select, update

        from bot.domain.models.account import VpnAccount

        now = datetime.now(timezone.utc)
        async with db.session() as session:
            stmt = (
                update(VpnAccount)
                .where(
                    VpnAccount.status == AccountStatus.ACTIVE,
                    VpnAccount.expire_at.is_not(None),
                    VpnAccount.expire_at < now,
                )
                .values(status=AccountStatus.EXPIRED)
            )
            await session.execute(stmt)
            logger.info("🕒 تسک mark_expired اجرا شد")

        # جلوگیری از هشدار unused
        _ = select
