"""هندلر خرید: انتخاب بسته → سرور → پرداخت → تحویل."""

from __future__ import annotations

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

from bot.core.database import db
from bot.core.exceptions import InsufficientBalanceError, PanelAPIError
from bot.domain.enums import PaymentMethod
from bot.handlers.messages import t
from bot.keyboards.user_kb import packages_kb, payment_methods_kb, servers_kb
from bot.middlewares.auth_middleware import auth_required
from bot.middlewares.logging_middleware import log_update
from bot.middlewares.rate_limit_middleware import rate_limited
from bot.repositories.order_repo import OrderRepository
from bot.repositories.package_repo import PackageRepository
from bot.repositories.server_repo import InboundRepository, ServerRepository
from bot.services.order_service import OrderService
from bot.services.payment_service import PaymentService
from bot.services.user_service import UserService
from bot.utils.formatter import format_datetime, format_price


@auth_required
@log_update
@rate_limited
async def shop_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """نمایش لیست بسته‌ها."""
    async with db.session() as session:
        packages = await PackageRepository(session).list_active()
    if not packages:
        await update.effective_message.reply_text(t("shop_no_packages"))
        return
    await update.effective_message.reply_html(
        t("shop_packages_title"), reply_markup=packages_kb(packages)
    )


@auth_required
@log_update
async def pkg_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """کاربر یک بسته را انتخاب کرد → نمایش سرورها."""
    query = update.callback_query
    await query.answer()
    _, _, pkg_id = query.data.split(":")
    async with db.session() as session:
        servers = await ServerRepository(session).list_active()
    if not servers:
        await query.edit_message_text(t("shop_no_servers"))
        return
    await query.edit_message_text(
        t("shop_select_server"), reply_markup=servers_kb(servers, int(pkg_id))
    )


@auth_required
@log_update
async def srv_selected(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """سرور انتخاب شد → ساخت Order + نمایش روش‌های پرداخت."""
    query = update.callback_query
    await query.answer()
    _, _, pkg_id, srv_id = query.data.split(":")

    user_db = context.user_data["db_user"]  # type: ignore[index]
    async with db.session() as session:
        pkg = await PackageRepository(session).get(int(pkg_id))
        server = await ServerRepository(session).get(int(srv_id))
        if not pkg or not server:
            await query.edit_message_text(t("unknown_error"))
            return
        inbounds = await InboundRepository(session).list_for_server(
            server.id, active_only=True
        )
        if not inbounds:
            await query.edit_message_text("اینباند فعالی روی این سرور نیست.")
            return
        inbound = inbounds[0]  # در حالت واقعی بر اساس پروتکل انتخاب می‌شود

        order_service = OrderService(session)
        order = await order_service.create_order(user_db, pkg, server, inbound)

    text = t(
        "shop_order_summary",
        package=pkg.name,
        traffic=pkg.traffic_gb,
        days=pkg.duration_days,
        server=f"{server.flag_emoji or '🌐'} {server.name}",
        price=format_price(order.amount_paid),
    )
    await query.edit_message_text(
        text, parse_mode="HTML", reply_markup=payment_methods_kb(order.id)
    )


@auth_required
@log_update
async def pay_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """پرداخت: wallet/card/crypto/cancel."""
    query = update.callback_query
    await query.answer()
    _, action, order_id = query.data.split(":")
    order_id_int = int(order_id)

    if action == "cancel":
        async with db.session() as session:
            order = await OrderRepository(session).get(order_id_int)
            if order:
                await OrderService(session).cancel(order, reason="user cancelled")
        await query.edit_message_text(t("cancelled"))
        return

    method_map = {
        "wallet": PaymentMethod.WALLET,
        "card": PaymentMethod.CARD,
        "crypto": PaymentMethod.CRYPTO,
    }
    method = method_map.get(action)
    if not method:
        return

    async with db.session() as session:
        order = await OrderRepository(session).get(order_id_int)
        user = context.user_data["db_user"]  # type: ignore[index]
        if not order or order.user_id != user.id:
            await query.edit_message_text(t("unknown_error"))
            return

        svc = PaymentService(session)
        if method == PaymentMethod.WALLET:
            result = await svc.verify(order, method)
            if not result.success:
                await query.edit_message_text(f"❌ {result.error}")
                return
            await query.edit_message_text(t("shop_processing"))
            try:
                account = await OrderService(session).provision(order)
            except (PanelAPIError, InsufficientBalanceError) as e:
                await query.message.reply_text(f"{t('shop_failed')}\n{e}")
                # بازگشت وجه
                await UserService(session).deposit(
                    user, order.amount_paid, description=f"بازگشت سفارش #{order.id}"
                )
                return
            server = await ServerRepository(session).get(account.server_id)
            await query.message.reply_html(
                t(
                    "shop_success",
                    package=order.package_id,
                    server=server.name if server else "—",
                    expire=format_datetime(account.expire_at),
                    config=account.config_link or "—",
                )
            )
        else:
            invoice = await svc.create_invoice(order, user, method)
            await query.edit_message_text(invoice.instructions, parse_mode="HTML")


def build_shop_handlers(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(pkg_selected, pattern=r"^shop:pkg:\d+$"))
    app.add_handler(CallbackQueryHandler(srv_selected, pattern=r"^shop:srv:\d+:\d+$"))
    app.add_handler(
        CallbackQueryHandler(pay_handler, pattern=r"^pay:(wallet|card|crypto|cancel):\d+$")
    )
