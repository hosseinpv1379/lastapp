"""هندلر پشتیبانی."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from bot.core.config import get_settings
from bot.handlers.messages import t
from bot.middlewares.auth_middleware import auth_required


@auth_required
async def support_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_html(
        t("support_text", handle=get_settings().support_username)
    )


def build_support_handlers(app: Application) -> None:
    app.add_handler(CommandHandler("support", support_cmd))
