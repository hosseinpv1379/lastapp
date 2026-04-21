"""مدیریت بسته‌ها (پکیج)."""

from __future__ import annotations

from decimal import Decimal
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
from bot.keyboards.admin_kb import package_detail, packages_list
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.package_repo import PackageRepository
from bot.utils.validator import sanitize_text, validate_decimal, validate_positive_int


class AddPkgStates(IntEnum):
    NAME = 1
    TRAFFIC = 2
    DURATION = 3
    PRICE = 4
    RESELLER = 5


@admin_required
@log_update
async def packages_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query:
        await query.answer()
    async with db.session() as session:
        packages = await PackageRepository(session).list_all_sorted()
    text = "📦 <b>بسته‌ها</b>"
    markup = packages_list(packages)
    if query:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=markup)
    else:
        await update.effective_message.reply_html(text, reply_markup=markup)


@admin_required
@log_update
async def view_pkg(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    pid = int(query.data.split(":")[-1])
    async with db.session() as session:
        pkg = await PackageRepository(session).get(pid)
    if not pkg:
        return
    text = (
        f"📦 <b>{pkg.name}</b>\n"
        f"ترافیک: {pkg.traffic_gb} GB\n"
        f"مدت: {pkg.duration_days} روز\n"
        f"قیمت: {pkg.price:,.0f} تومان\n"
        f"نمایندگی: {pkg.reseller_price or '—'}\n"
        f"فعال: {'✅' if pkg.is_active else '❌'}"
    )
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=package_detail(pkg))


@admin_required
@log_update
async def toggle_pkg(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    pid = int(query.data.split(":")[-1])
    async with db.session() as session:
        pkg = await PackageRepository(session).get(pid)
        if pkg:
            pkg.is_active = not pkg.is_active
            await session.flush()
    await view_pkg(update, context)


@admin_required
@log_update
async def clone_pkg(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    pid = int(query.data.split(":")[-1])
    async with db.session() as session:
        repo = PackageRepository(session)
        pkg = await repo.get(pid)
        if pkg:
            await repo.create(
                name=f"{pkg.name} (کپی)",
                description=pkg.description,
                traffic_gb=pkg.traffic_gb,
                duration_days=pkg.duration_days,
                price=pkg.price,
                reseller_price=pkg.reseller_price,
                is_active=False,
                allowed_inbound_protocols=pkg.allowed_inbound_protocols,
                display_order=pkg.display_order,
            )
    await packages_menu(update, context)


@admin_required
@log_update
async def delete_pkg(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    pid = int(query.data.split(":")[-1])
    async with db.session() as session:
        repo = PackageRepository(session)
        pkg = await repo.get(pid)
        if pkg:
            await repo.delete(pkg)
    await packages_menu(update, context)


# ───── Add package conversation ─────
@admin_required
@log_update
async def add_pkg_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(t("pkg_ask_name"))
    context.user_data["new_pkg"] = {}  # type: ignore[union-attr]
    return AddPkgStates.NAME


async def pkg_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["new_pkg"]["name"] = sanitize_text(update.message.text, 64)  # type: ignore[union-attr]
    await update.message.reply_text(t("pkg_ask_traffic"))
    return AddPkgStates.TRAFFIC


async def pkg_traffic(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        gb = validate_decimal(update.message.text, min_val=0)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return AddPkgStates.TRAFFIC
    context.user_data["new_pkg"]["traffic_gb"] = gb  # type: ignore[union-attr]
    await update.message.reply_text(t("pkg_ask_duration"))
    return AddPkgStates.DURATION


async def pkg_duration(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        days = validate_positive_int(update.message.text, min_val=1, max_val=3650)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return AddPkgStates.DURATION
    context.user_data["new_pkg"]["duration_days"] = days  # type: ignore[union-attr]
    await update.message.reply_text(t("pkg_ask_price"))
    return AddPkgStates.PRICE


async def pkg_price(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    try:
        price = validate_decimal(update.message.text, min_val=0)
    except ValueError as e:
        await update.message.reply_text(f"⚠️ {e}")
        return AddPkgStates.PRICE
    context.user_data["new_pkg"]["price"] = price  # type: ignore[union-attr]
    await update.message.reply_text(t("pkg_ask_reseller_price"))
    return AddPkgStates.RESELLER


async def pkg_reseller(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    txt = update.message.text.strip()
    reseller: Decimal | None = None
    if txt != "-":
        try:
            reseller = validate_decimal(txt, min_val=0)
        except ValueError as e:
            await update.message.reply_text(f"⚠️ {e}")
            return AddPkgStates.RESELLER
    data = context.user_data["new_pkg"]  # type: ignore[index]
    data["reseller_price"] = reseller
    async with db.session() as session:
        pkg = await PackageRepository(session).create(
            **data,
            is_active=True,
            allowed_inbound_protocols=[],
            display_order=0,
        )
    await update.message.reply_text(f"{t('pkg_created')} #{pkg.id}")
    context.user_data.clear()  # type: ignore[union-attr]
    return ConversationHandler.END


def build_package_handlers(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(packages_menu, pattern=r"^adm:pkg$"))
    app.add_handler(CallbackQueryHandler(view_pkg, pattern=r"^adm:pkg:view:\d+$"))
    app.add_handler(CallbackQueryHandler(toggle_pkg, pattern=r"^adm:pkg:toggle:\d+$"))
    app.add_handler(CallbackQueryHandler(clone_pkg, pattern=r"^adm:pkg:clone:\d+$"))
    app.add_handler(CallbackQueryHandler(delete_pkg, pattern=r"^adm:pkg:del:\d+$"))

    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_pkg_start, pattern=r"^adm:pkg:add$")],
        states={
            AddPkgStates.NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, pkg_name)],
            AddPkgStates.TRAFFIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, pkg_traffic)],
            AddPkgStates.DURATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, pkg_duration)],
            AddPkgStates.PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, pkg_price)],
            AddPkgStates.RESELLER: [MessageHandler(filters.TEXT & ~filters.COMMAND, pkg_reseller)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        name="add_package",
        persistent=False,
        per_message=False,
        per_chat=True,
    )
    app.add_handler(conv)
