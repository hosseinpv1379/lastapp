"""توابع و ثابت‌های مشترک بین handler ها."""

from __future__ import annotations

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
        return
    async with db.session() as session:
        service = UserService(session)
        user, is_new = await service.ensure_user(
            tg_user.id, tg_user.username, tg_user.full_name
        )
    is_admin = user.role in ADMIN_ROLES
    text = t("welcome_new", name=tg_user.full_name or "") if is_new else t("welcome")
    await update.effective_message.reply_html(text, reply_markup=main_menu(is_admin))


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """هندلر /cancel مشترک."""
    if update.effective_message:
        await update.effective_message.reply_text(t("cancelled"))
    context.user_data.clear()  # type: ignore[union-attr]
    from telegram.ext import ConversationHandler

    return ConversationHandler.END
