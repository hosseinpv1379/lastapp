"""سرویس اعلان به کاربران و ادمین‌ها."""

from __future__ import annotations

from collections.abc import Iterable

from loguru import logger
from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import Forbidden, TelegramError


class NotificationService:
    """ابزار ارسال پیام با ضدمقاومت در برابر خطا."""

    def __init__(self, bot: Bot) -> None:
        self.bot = bot

    async def send(
        self,
        telegram_id: int,
        text: str,
        parse_mode: str = ParseMode.HTML,
        disable_preview: bool = True,
        reply_markup=None,
    ) -> bool:
        try:
            await self.bot.send_message(
                chat_id=telegram_id,
                text=text,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_preview,
                reply_markup=reply_markup,
            )
            return True
        except Forbidden:
            logger.warning(f"کاربر {telegram_id} ربات را بلاک کرده است")
            return False
        except TelegramError as e:
            logger.warning(f"ارسال پیام به {telegram_id} ناموفق: {e}")
            return False

    async def broadcast(
        self, telegram_ids: Iterable[int], text: str, parse_mode: str = ParseMode.HTML
    ) -> tuple[int, int]:
        success = failed = 0
        for tid in telegram_ids:
            ok = await self.send(tid, text, parse_mode=parse_mode)
            if ok:
                success += 1
            else:
                failed += 1
        return success, failed
