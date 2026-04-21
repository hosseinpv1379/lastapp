"""ساخت گروهی اکانت با progress-bar زنده."""

from __future__ import annotations

import asyncio
import io
from enum import IntEnum

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from bot.api.xui_client import XUIClient
from bot.core.database import db
from bot.domain.schemas.account import ClientConfig
from bot.handlers.common import cancel_conversation
from bot.handlers.messages import t
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.server_repo import InboundRepository, ServerRepository
from bot.services.panel_service import PanelService
from bot.utils.validator import sanitize_text, validate_positive_int


class BulkStates(IntEnum):
    PICK_INBOUND = 1
    COUNT = 2
    PREFIX = 3
    TRAFFIC = 4
    DURATION = 5


@admin_required
@log_update
async def bulk_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    async with db.session() as session:
        servers = await ServerRepository(session).list_active()
    if not servers:
        await query.edit_message_text("ابتدا یک سرور اضافه کنید.")
        return ConversationHandler.END
    async with db.session() as session:
        inbounds = []
        for srv in servers:
            inb = await InboundRepository(session).list_for_server(srv.id, active_only=True)
            for i in inb:
                inbounds.append((srv, i))
    if not inbounds:
        await query.edit_message_text("اینباند فعالی پیدا نشد. ابتدا سنک کنید.")
        return ConversationHandler.END
    buttons = [
        [
            InlineKeyboardButton(
                f"{srv.name} | {i.protocol}:{i.port}",
                callback_data=f"blk:pick:{srv.id}:{i.id}",
            )
        ]
        for srv, i in inbounds[:30]
    ]
    await query.edit_message_text(t("bulk_ask_inbound"), reply_markup=InlineKeyboardMarkup(buttons))
    context.user_data["bulk"] = {}  # type: ignore[union-attr]
    return BulkStates.PICK_INBOUND


async def bulk_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    _, _, srv_id, inb_id = query.data.split(":")
    context.user_data["bulk"].update({"server_id": int(srv_id), "inbound_id": int(inb_id)})  # type: ignore[union-attr]
    await query.edit_message_text(t("bulk_ask_count"))
    return BulkStates.COUNT


async def bulk_count(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        n = validate_positive_int(update.message.text, min_val=1, max_val=500)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return BulkStates.COUNT
    context.user_data["bulk"]["count"] = n  # type: ignore[union-attr]
    await update.message.reply_text(t("bulk_ask_prefix"))
    return BulkStates.PREFIX


async def bulk_prefix(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["bulk"]["prefix"] = sanitize_text(update.message.text, 32)  # type: ignore[union-attr]
    await update.message.reply_text(t("bulk_ask_traffic"))
    return BulkStates.TRAFFIC


async def bulk_traffic(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        gb = validate_positive_int(update.message.text, min_val=0, max_val=10000)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return BulkStates.TRAFFIC
    context.user_data["bulk"]["traffic_gb"] = gb  # type: ignore[union-attr]
    await update.message.reply_text(t("bulk_ask_duration"))
    return BulkStates.DURATION


async def bulk_duration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        days = validate_positive_int(update.message.text, min_val=0, max_val=3650)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return BulkStates.DURATION

    data = context.user_data["bulk"]  # type: ignore[index]
    data["duration_days"] = days

    status = await update.message.reply_text(t("bulk_progress", done=0, total=data["count"]))

    from datetime import datetime, timedelta, timezone

    # ساخت لیست clientها
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    expiry_ms = (
        int((datetime.now(timezone.utc) + timedelta(days=days)).timestamp() * 1000)
        if days > 0
        else 0
    )
    total_bytes = data["traffic_gb"] * (1024**3)
    prefix = data["prefix"] or "bulk_"

    clients = [
        ClientConfig(
            id=XUIClient.new_client_uuid(),
            email=f"{prefix}{now_ms}_{idx}",
            total_gb=total_bytes,
            expiry_time=expiry_ms,
            enable=True,
        )
        for idx in range(1, data["count"] + 1)
    ]

    async with db.session() as session:
        srv = await ServerRepository(session).get(data["server_id"])
        inb = await InboundRepository(session).get(data["inbound_id"])
        if not (srv and inb):
            await status.edit_text(t("unknown_error"))
            return ConversationHandler.END
        client = PanelService(session).build_client(srv)

    success = 0
    failed: list[str] = []
    batch = 10
    try:
        for i in range(0, len(clients), batch):
            chunk = clients[i : i + batch]
            results = await client.bulk_add_clients(inb.inbound_id, chunk)
            for c, ok, err in results:
                if ok:
                    success += 1
                else:
                    failed.append(f"{c.email} — {err}")
            try:
                await status.edit_text(
                    t("bulk_progress", done=success + len(failed), total=data["count"])
                )
            except Exception:
                pass
            await asyncio.sleep(0.2)
    finally:
        await client.close()

    await status.edit_text(t("bulk_done", ok=success, fail=len(failed)))
    if failed:
        buf = io.BytesIO("\n".join(failed).encode())
        buf.name = "failed.txt"
        await update.message.reply_document(buf, caption="لیست ناموفق‌ها")
    # ارسال لیست کانفیگ‌ها
    links = [
        f"{inb.protocol}://{c.id}@{srv.host}:{inb.port}#{c.email}"
        for c in clients[:success]
    ]
    if links:
        cfg = io.BytesIO("\n".join(links).encode())
        cfg.name = "accounts.txt"
        await update.message.reply_document(cfg, caption="📥 کانفیگ‌های ساخته‌شده")
    context.user_data.clear()  # type: ignore[union-attr]
    return ConversationHandler.END


def build_bulk_handlers(app: Application) -> None:
    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(bulk_start, pattern=r"^adm:blk$")],
        states={
            BulkStates.PICK_INBOUND: [CallbackQueryHandler(bulk_pick, pattern=r"^blk:pick:\d+:\d+$")],
            BulkStates.COUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, bulk_count)],
            BulkStates.PREFIX: [MessageHandler(filters.TEXT & ~filters.COMMAND, bulk_prefix)],
            BulkStates.TRAFFIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, bulk_traffic)],
            BulkStates.DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, bulk_duration)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        name="bulk_account",
        persistent=False,
        per_message=False,
        per_chat=True,
    )
    app.add_handler(conv)
