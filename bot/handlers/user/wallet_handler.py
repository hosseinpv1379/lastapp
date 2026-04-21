"""کیف پول: مشاهده موجودی، تاریخچه، شارژ."""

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

from bot.core.config import get_settings
from bot.core.database import db
from bot.handlers.common import cancel_conversation
from bot.handlers.messages import t
from bot.keyboards.user_kb import wallet_kb
from bot.middlewares.auth_middleware import auth_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.user_repo import WalletTransactionRepository
from bot.utils.formatter import format_price
from bot.utils.validator import validate_decimal


class DepositStates(IntEnum):
    ASK_AMOUNT = 1


@auth_required
@log_update
async def wallet_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = context.user_data["db_user"]  # type: ignore[index]
    text = t("wallet_balance", balance=format_price(user.wallet_balance, ""))
    await update.effective_message.reply_html(text, reply_markup=wallet_kb())


@auth_required
@log_update
async def wallet_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user = context.user_data["db_user"]  # type: ignore[index]
    async with db.session() as session:
        txs = await WalletTransactionRepository(session).list_for_user(user.id, limit=15)
    if not txs:
        await query.edit_message_text(t("wallet_no_tx"))
        return
    lines = [t("wallet_history"), ""]
    for tx in txs:
        sign = "➕" if tx.amount > 0 else "➖"
        lines.append(
            f"{sign} {format_price(abs(tx.amount))} | {tx.type.value} | {tx.description or '-'}"
        )
    await query.edit_message_text("\n".join(lines))


@auth_required
@log_update
async def deposit_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(t("wallet_ask_amount"))
    return DepositStates.ASK_AMOUNT


async def deposit_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        amount = validate_decimal(update.message.text, min_val=1000)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return DepositStates.ASK_AMOUNT
    s = get_settings()
    await update.message.reply_html(
        t(
            "wallet_deposit_pending",
            amount=format_price(amount, ""),
            card=s.card_number,
            holder=s.card_holder,
        )
    )
    # در نسخهٔ واقعی: ذخیره درخواست در جدول deposit_requests و ارسال به ادمین
    return ConversationHandler.END


def build_wallet_handlers(app: Application) -> None:
    app.add_handler(CommandHandler("wallet", wallet_cmd))
    app.add_handler(CallbackQueryHandler(wallet_history, pattern=r"^wallet:history$"))
    deposit_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(deposit_start, pattern=r"^wallet:deposit$")],
        states={
            DepositStates.ASK_AMOUNT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, deposit_amount)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        name="deposit",
        persistent=False,
        per_message=False,
        per_chat=True,
    )
    app.add_handler(deposit_conv)
