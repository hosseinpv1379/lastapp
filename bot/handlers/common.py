"""توابع و ثابت‌های مشترک بین handler ها."""

from __future__ import annotations

from html import escape as html_escape

from loguru import logger
from telegram import Update
from telegram.ext import ContextTypes

from bot.core.database import db
from bot.domain.enums import UserRole
from bot.handlers.messages import t
from bot.keyboards.user_kb import main_menu
from bot.services.user_service import UserService


ADMIN_ROLES = {UserRole.ADMIN, UserRole.SUPERADMIN}


async def send_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش منوی اصلی با توجه به نقش کاربر."""
    tg_user = update.effective_user
    if tg_user is None or update.effective_message is None:
        logger.warning("send_main_menu: tg_user یا effective_message تهی است")
        return

    logger.info(f"send_main_menu: شروع برای {tg_user.id}")
    try:
        async with db.session() as session:
            service = UserService(session)
            user, is_new = await service.ensure_user(
                tg_user.id, tg_user.username, tg_user.full_name
            )
        logger.info(
            f"send_main_menu: user.id={user.id} role={user.role!r} is_new={is_new}"
        )
    except Exception as e:  # noqa: BLE001
        logger.exception(f"خطا در ensure_user: {e}")
        await update.effective_message.reply_text(
            "❌ خطا در راه‌اندازی حساب. لطفاً دوباره /start بزنید."
        )
        return

    is_admin = user.role in ADMIN_ROLES
    safe_name = html_escape(tg_user.full_name or "")
    text = t("welcome_new", name=safe_name) if is_new else t("welcome")
    kb = main_menu(is_admin)

    try:
        await update.effective_message.reply_html(text, reply_markup=kb)
        logger.info(f"send_main_menu: ✅ welcome ارسال شد به {tg_user.id}")
    except Exception as e:  # noqa: BLE001
        logger.exception(f"خطا در ارسال welcome (HTML) به {tg_user.id}: {e}")
        # fallback بدون HTML در صورت ایراد parse
        try:
            plain = text.replace("<b>", "").replace("</b>", "").replace("<code>", "").replace("</code>", "")
            await update.effective_message.reply_text(plain, reply_markup=kb)
            logger.info(f"send_main_menu: ✅ welcome (plain) ارسال شد به {tg_user.id}")
        except Exception as e2:  # noqa: BLE001
            logger.exception(f"خطا در ارسال welcome (plain) به {tg_user.id}: {e2}")


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """هندلر /cancel مشترک."""
    if update.effective_message:
        await update.effective_message.reply_text(t("cancelled"))
    if context.user_data is not None:
        context.user_data.clear()
    from telegram.ext import ConversationHandler

    return ConversationHandler.END
