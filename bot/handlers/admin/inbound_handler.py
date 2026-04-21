"""مدیریت Inbound ها."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

from bot.core.database import db
from bot.handlers.messages import t
from bot.keyboards.admin_kb import inbounds_list
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.server_repo import InboundRepository, ServerRepository


@admin_required
@log_update
async def list_inbounds(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    async with db.session() as session:
        servers = await ServerRepository(session).list_active()
    if not servers:
        await query.edit_message_text("سروری ثبت نشده.")
        return
    # نمایش اولین سرور به‌طور پیش‌فرض؛ کاربر می‌تواند از منوی سرور جابجا شود.
    srv = servers[0]
    async with db.session() as session:
        inbounds = await InboundRepository(session).list_for_server(srv.id)
    await query.edit_message_text(
        f"📡 Inbound های <b>{srv.name}</b>",
        parse_mode="HTML",
        reply_markup=inbounds_list(inbounds, srv.id),
    )


@admin_required
@log_update
async def toggle_inbound(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    inbound_id = int(query.data.split(":")[-1])
    async with db.session() as session:
        inb = await InboundRepository(session).get(inbound_id)
        if inb:
            inb.is_active = not inb.is_active
            await session.flush()
    await query.answer(t("pkg_toggled"), show_alert=False)


def build_inbound_handlers(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(list_inbounds, pattern=r"^adm:inb$"))
    app.add_handler(CallbackQueryHandler(toggle_inbound, pattern=r"^adm:inb:toggle:\d+$"))
