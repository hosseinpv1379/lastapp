"""هندلر /start و پروفایل و معرفی دوستان."""

from __future__ import annotations

from loguru import logger
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from bot.core.config import get_settings
from bot.core.database import db
from bot.domain.enums import TransactionType
from bot.handlers.common import send_main_menu
from bot.handlers.messages import t
from bot.middlewares.auth_middleware import auth_required
from bot.middlewares.logging_middleware import log_update
from bot.middlewares.rate_limit_middleware import rate_limited
from bot.repositories.order_repo import OrderRepository
from bot.repositories.user_repo import UserRepository, WalletTransactionRepository
from bot.services.user_service import UserService


@log_update
@rate_limited
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    tg_user = update.effective_user
    if tg_user is None:
        return
    logger.info(
        f"📥 /start از کاربر {tg_user.id} ({tg_user.username or '-'}) دریافت شد"
    )
    ref_code: str | None = None
    if context.args:
        arg = context.args[0]
        if arg.startswith("ref_"):
            ref_code = arg[4:]

    try:
        async with db.session() as session:
            await UserService(session).ensure_user(
                tg_user.id, tg_user.username, tg_user.full_name, referred_by_code=ref_code
            )
        logger.info(f"start_cmd: ensure_user تکمیل شد برای {tg_user.id}")
    except Exception as e:  # noqa: BLE001
        logger.exception(f"خطا در ensure_user (start_cmd): {e}")
        if update.effective_message:
            await update.effective_message.reply_text(
                "❌ خطا در ثبت‌نام. لطفاً کمی بعد دوباره تلاش کنید."
            )
        return

    await send_main_menu(update, context)


async def myid_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش telegram_id کاربر — برای تنظیم SUPERADMIN_IDS."""
    tg_user = update.effective_user
    if tg_user is None or update.effective_message is None:
        return
    await update.effective_message.reply_html(
        f"🆔 شناسهٔ تلگرام شما:\n<code>{tg_user.id}</code>\n\n"
        f"برای ادمین شدن، این عدد را در فایل <code>.env</code> در متغیر "
        f"<code>SUPERADMIN_IDS</code> قرار دهید و ربات را restart کنید."
    )


@auth_required
@log_update
async def profile_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = context.user_data["db_user"]  # type: ignore[index]
    async with db.session() as session:
        orders_count = await OrderRepository(session).count(user_id=user.id)
    text = t(
        "profile",
        tg_id=user.telegram_id,
        name=user.full_name or "—",
        role=user.role.value,
        balance=f"{float(user.wallet_balance):,.0f}",
        orders=orders_count,
        ref=user.referral_code,
    )
    await update.effective_message.reply_html(text)


@auth_required
@log_update
async def referral_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = context.user_data["db_user"]  # type: ignore[index]
    bot_username = get_settings().bot_username
    link = f"https://t.me/{bot_username}?start=ref_{user.referral_code}"
    async with db.session() as session:
        ref_count = await UserRepository(session).count(referred_by_id=user.id)
        earned = await WalletTransactionRepository(session).sum_by_type(
            user.id, TransactionType.REFERRAL
        )
    text = t(
        "referral_info",
        link=link,
        count=ref_count,
        earned=f"{float(earned):,.0f}",
        pct=get_settings().referral_commission_pct,
    )
    await update.effective_message.reply_html(text)


async def menu_router(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """مسیردهی دکمه‌های منوی اصلی به هندلرهای مناسب."""
    if update.message is None or update.message.text is None:
        return
    text = update.message.text

    if text == t("menu_profile"):
        await profile_cmd(update, context)
    elif text == t("menu_referral"):
        await referral_cmd(update, context)
    elif text == t("menu_support"):
        from bot.handlers.user.support_handler import support_cmd

        await support_cmd(update, context)
    elif text == t("menu_shop"):
        from bot.handlers.user.shop_handler import shop_cmd

        await shop_cmd(update, context)
    elif text == t("menu_accounts"):
        from bot.handlers.user.account_handler import my_accounts_cmd

        await my_accounts_cmd(update, context)
    elif text == t("menu_wallet"):
        from bot.handlers.user.wallet_handler import wallet_cmd

        await wallet_cmd(update, context)
    elif text == t("menu_admin"):
        from bot.handlers.admin.menu_handler import admin_menu_cmd

        await admin_menu_cmd(update, context)


def build_start_handlers(app: Application) -> None:
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("profile", profile_cmd))
    app.add_handler(CommandHandler("referral", referral_cmd))
    app.add_handler(CommandHandler("myid", myid_cmd))
    # Fallback برای دکمه‌های کیبورد اصلی
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, menu_router), group=10
    )
