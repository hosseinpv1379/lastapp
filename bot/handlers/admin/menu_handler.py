"""منوی اصلی ادمین."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from bot.handlers.messages import t
from bot.keyboards.admin_kb import admin_main
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update


@admin_required
@log_update
async def admin_menu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            t("admin_welcome"), reply_markup=admin_main(), parse_mode="HTML"
        )
    else:
        await update.effective_message.reply_html(
            t("admin_welcome"), reply_markup=admin_main()
        )


def build_admin_menu_handlers(app: Application) -> None:
    app.add_handler(CommandHandler("admin", admin_menu_cmd))
    app.add_handler(CallbackQueryHandler(admin_menu_cmd, pattern=r"^adm:home$"))
