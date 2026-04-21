"""پیام همگانی به کاربران."""

from __future__ import annotations

from enum import IntEnum

from sqlalchemy import select
from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from bot.core.database import db
from bot.domain.models.user import User
from bot.handlers.common import cancel_conversation
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update
from bot.services.notification_service import NotificationService


class BroadcastStates(IntEnum):
    ASK_TEXT = 1
    CONFIRM = 2


@admin_required
@log_update
async def broadcast_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("✍️ متن پیام همگانی را ارسال کنید. (HTML پشتیبانی می‌شود)")
    return BroadcastStates.ASK_TEXT


async def broadcast_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["broadcast_text"] = update.message.text_html or update.message.text  # type: ignore[union-attr]
    await update.message.reply_html(
        f"پیش‌نمایش:\n\n{context.user_data['broadcast_text']}\n\nبرای ارسال /send یا /cancel."  # type: ignore[index]
    )
    return BroadcastStates.CONFIRM


async def broadcast_send(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = context.user_data.get("broadcast_text")  # type: ignore[union-attr]
    if not text:
        await update.message.reply_text("متنی ذخیره نشده.")
        return ConversationHandler.END
    async with db.session() as session:
        result = await session.execute(select(User.telegram_id).where(User.is_banned.is_(False)))
        ids = [row[0] for row in result.all()]
    notifier = NotificationService(context.bot)
    ok, fail = await notifier.broadcast(ids, text)
    await update.message.reply_text(f"✅ ارسال شد: {ok} | ❌ ناموفق: {fail}")
    context.user_data.clear()  # type: ignore[union-attr]
    return ConversationHandler.END


def build_broadcast_handlers(app: Application) -> None:
    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(broadcast_start, pattern=r"^adm:brd$")],
        states={
            BroadcastStates.ASK_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, broadcast_text)
            ],
            BroadcastStates.CONFIRM: [CommandHandler("send", broadcast_send)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        name="broadcast",
        persistent=False,
        per_message=False,
        per_chat=True,
    )
    app.add_handler(conv)
