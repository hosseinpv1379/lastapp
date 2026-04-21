"""نمایش و مدیریت سرویس‌های خریداری‌شدهٔ کاربر."""

from __future__ import annotations

from io import BytesIO

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

from bot.core.database import db
from bot.domain.enums import AccountStatus
from bot.handlers.messages import t
from bot.keyboards.user_kb import account_actions_kb
from bot.middlewares.auth_middleware import auth_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.account_repo import AccountRepository
from bot.repositories.server_repo import ServerRepository
from bot.services.panel_service import PanelService
from bot.utils.formatter import (
    days_left,
    format_datetime,
    format_gb,
    progress_bar,
    qr_png_bytes,
)


@auth_required
@log_update
async def my_accounts_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = context.user_data["db_user"]  # type: ignore[index]
    async with db.session() as session:
        accounts = await AccountRepository(session).list_for_user(user.id, limit=20)
    if not accounts:
        await update.effective_message.reply_text(t("accounts_empty"))
        return
    lines = [t("accounts_title"), ""]
    for a in accounts:
        used = (a.used_upload_bytes + a.used_download_bytes) / (1024**3)
        lines.append(
            t(
                "account_item",
                id=a.id,
                remark=a.remark or "—",
                used=f"{used:.2f}",
                total=format_gb(a.traffic_gb),
                days_left=days_left(a.expire_at),
                status=a.status.value,
            )
        )
        lines.append("")
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup

    buttons = [
        [InlineKeyboardButton(f"#{a.id}", callback_data=f"acc:view:{a.id}")] for a in accounts
    ]
    await update.effective_message.reply_html(
        "\n".join(lines), reply_markup=InlineKeyboardMarkup(buttons)
    )


@auth_required
@log_update
async def view_account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    _, _, acc_id = query.data.split(":")
    async with db.session() as session:
        account = await AccountRepository(session).get(int(acc_id))
        if not account:
            await query.edit_message_text(t("unknown_error"))
            return
        server = await ServerRepository(session).get(account.server_id)

    used = (account.used_upload_bytes + account.used_download_bytes) / (1024**3)
    text = t(
        "account_detail",
        id=account.id,
        remark=account.remark or "—",
        server=server.name if server else "—",
        used=f"{used:.2f}",
        total=format_gb(account.traffic_gb),
        expire=format_datetime(account.expire_at),
        status=account.status.value,
        config=account.config_link or "—",
    )
    await query.edit_message_text(
        text + "\n" + progress_bar(used, float(account.traffic_gb)),
        parse_mode="HTML",
        reply_markup=account_actions_kb(account),
    )


@auth_required
@log_update
async def show_qr(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    _, _, acc_id = query.data.split(":")
    async with db.session() as session:
        account = await AccountRepository(session).get(int(acc_id))
    if not account or not account.config_link:
        await query.answer("کانفیگ یافت نشد", show_alert=True)
        return
    png = qr_png_bytes(account.config_link)
    bio = BytesIO(png)
    bio.name = "config.png"
    await query.message.reply_photo(bio, caption=f"QR سرویس #{account.id}")


@auth_required
@log_update
async def delete_account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    _, _, acc_id = query.data.split(":")
    async with db.session() as session:
        account = await AccountRepository(session).get(int(acc_id))
        if not account:
            await query.edit_message_text(t("unknown_error"))
            return
        server = await ServerRepository(session).get(account.server_id)
        if server:
            await PanelService(session).delete_client(
                server, account.inbound_id, account.client_uuid
            )
        account.status = AccountStatus.DELETED
        await session.flush()
    await query.edit_message_text(t("account_deleted"))


def build_account_handlers(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(view_account, pattern=r"^acc:view:\d+$"))
    app.add_handler(CallbackQueryHandler(show_qr, pattern=r"^acc:qr:\d+$"))
    app.add_handler(CallbackQueryHandler(delete_account, pattern=r"^acc:del:\d+$"))
