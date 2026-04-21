"""مدیریت سرور: CRUD + تست اتصال + سنک."""

from __future__ import annotations

from enum import IntEnum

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
from bot.handlers.common import cancel_conversation
from bot.handlers.messages import t
from bot.keyboards.admin_kb import server_detail, servers_list, yes_no
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.server_repo import ServerRepository
from bot.services.panel_service import PanelService
from bot.utils.validator import validate_host, validate_port, sanitize_text


class AddServerStates(IntEnum):
    NAME = 1
    HOST = 2
    PORT = 3
    USER = 4
    PASS = 5
    PATH = 6
    HTTPS = 7
    CONFIRM = 8


@admin_required
@log_update
async def servers_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query:
        await query.answer()
    async with db.session() as session:
        servers = await ServerRepository(session).get_all()
    text = t("srv_list_empty") if not servers else "🌐 <b>سرورهای ثبت‌شده</b>"
    markup = servers_list(servers)
    if query:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await update.effective_message.reply_html(text, reply_markup=markup)


@admin_required
@log_update
async def view_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    srv_id = int(query.data.split(":")[-1])
    async with db.session() as session:
        srv = await ServerRepository(session).get(srv_id)
    if not srv:
        await query.edit_message_text(t("unknown_error"))
        return
    text = (
        f"🌐 <b>{srv.name}</b>\n"
        f"Host: <code>{srv.host}:{srv.port}</code>\n"
        f"Path: <code>{srv.panel_path}</code>\n"
        f"HTTPS: {'✅' if srv.use_https else '❌'}\n"
        f"Active: {'✅' if srv.is_active else '❌'}\n"
        f"Clients: {srv.current_clients}/{srv.max_clients}"
    )
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=server_detail(srv))


@admin_required
@log_update
async def test_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("در حال تست...")
    srv_id = int(query.data.split(":")[-1])
    async with db.session() as session:
        srv = await ServerRepository(session).get(srv_id)
        if not srv:
            return
        ok, latency, err = await PanelService(session).test_connection(srv)
    if ok:
        await query.message.reply_text(t("srv_test_ok", ms=latency))
    else:
        await query.message.reply_text(t("srv_test_fail", err=err))


@admin_required
@log_update
async def sync_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("در حال سنک...")
    srv_id = int(query.data.split(":")[-1])
    async with db.session() as session:
        srv = await ServerRepository(session).get(srv_id)
        if not srv:
            return
        try:
            n = await PanelService(session).sync_inbounds(srv)
        except Exception as e:  # noqa: BLE001
            await query.message.reply_text(f"❌ {e}")
            return
    await query.message.reply_text(t("srv_sync_done", n=n))


@admin_required
@log_update
async def toggle_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    srv_id = int(query.data.split(":")[-1])
    async with db.session() as session:
        srv = await ServerRepository(session).get(srv_id)
        if srv:
            srv.is_active = not srv.is_active
            await session.flush()
    await view_server(update, context)


@admin_required
@log_update
async def delete_server_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    srv_id = int(query.data.split(":")[-1])
    await query.edit_message_text(
        f"آیا از حذف سرور اطمینان دارید؟ (اکانت‌های وابسته حفظ می‌شوند ولی غیرقابل سنک می‌شوند.)",
        reply_markup=yes_no(f"adm:srv:delyes:{srv_id}", "adm:srv"),
    )


@admin_required
@log_update
async def delete_server_yes(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    srv_id = int(query.data.split(":")[-1])
    async with db.session() as session:
        repo = ServerRepository(session)
        srv = await repo.get(srv_id)
        if srv:
            await repo.delete(srv)
    await query.edit_message_text(t("srv_removed"))


# ───── Conversation: Add Server ─────
@admin_required
@log_update
async def add_server_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(t("srv_ask_name"))
    context.user_data["new_srv"] = {}  # type: ignore[union-attr]
    return AddServerStates.NAME


async def srv_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_srv"]["name"] = sanitize_text(update.message.text, 64)  # type: ignore[union-attr]
    await update.message.reply_text(t("srv_ask_host"))
    return AddServerStates.HOST


async def srv_host(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        host = validate_host(update.message.text)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return AddServerStates.HOST
    context.user_data["new_srv"]["host"] = host  # type: ignore[union-attr]
    await update.message.reply_text(t("srv_ask_port"))
    return AddServerStates.PORT


async def srv_port(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        port = validate_port(update.message.text)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return AddServerStates.PORT
    context.user_data["new_srv"]["port"] = port  # type: ignore[union-attr]
    await update.message.reply_text(t("srv_ask_user"))
    return AddServerStates.USER


async def srv_user(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_srv"]["username"] = sanitize_text(update.message.text, 64)  # type: ignore[union-attr]
    await update.message.reply_text(t("srv_ask_pass"))
    return AddServerStates.PASS


async def srv_pass(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_srv"]["password"] = update.message.text  # type: ignore[union-attr]
    await update.message.reply_text(t("srv_ask_path"))
    return AddServerStates.PATH


async def srv_path(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_srv"]["panel_path"] = sanitize_text(update.message.text, 128)  # type: ignore[union-attr]
    await update.message.reply_text(t("srv_ask_https"), reply_markup=yes_no("srv:https:yes", "srv:https:no"))
    return AddServerStates.HTTPS


async def srv_https(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    data = context.user_data["new_srv"]  # type: ignore[index]
    data["use_https"] = query.data.endswith("yes")
    async with db.session() as session:
        srv = await PanelService(session).create_server(**data)
    await query.edit_message_text(f"{t('srv_created')}\n#{srv.id} — {srv.name}")
    context.user_data.clear()  # type: ignore[union-attr]
    return ConversationHandler.END


def build_server_handlers(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(servers_menu, pattern=r"^adm:srv$"))
    app.add_handler(CallbackQueryHandler(view_server, pattern=r"^adm:srv:view:\d+$"))
    app.add_handler(CallbackQueryHandler(test_server, pattern=r"^adm:srv:test:\d+$"))
    app.add_handler(CallbackQueryHandler(sync_server, pattern=r"^adm:srv:sync:\d+$"))
    app.add_handler(CallbackQueryHandler(toggle_server, pattern=r"^adm:srv:toggle:\d+$"))
    app.add_handler(CallbackQueryHandler(delete_server_confirm, pattern=r"^adm:srv:del:\d+$"))
    app.add_handler(CallbackQueryHandler(delete_server_yes, pattern=r"^adm:srv:delyes:\d+$"))

    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_server_start, pattern=r"^adm:srv:add$")],
        states={
            AddServerStates.NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, srv_name)],
            AddServerStates.HOST: [MessageHandler(filters.TEXT & ~filters.COMMAND, srv_host)],
            AddServerStates.PORT: [MessageHandler(filters.TEXT & ~filters.COMMAND, srv_port)],
            AddServerStates.USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, srv_user)],
            AddServerStates.PASS: [MessageHandler(filters.TEXT & ~filters.COMMAND, srv_pass)],
            AddServerStates.PATH: [MessageHandler(filters.TEXT & ~filters.COMMAND, srv_path)],
            AddServerStates.HTTPS: [CallbackQueryHandler(srv_https, pattern=r"^srv:https:(yes|no)$")],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        name="add_server",
        persistent=False,
        per_message=False,
        per_chat=True,
    )
    app.add_handler(conv)
