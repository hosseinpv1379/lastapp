"""داشبورد آماری ادمین."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from telegram import Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

from bot.core.database import db
from bot.handlers.messages import t
from bot.middlewares.auth_middleware import admin_required
from bot.middlewares.logging_middleware import log_update
from bot.repositories.account_repo import AccountRepository
from bot.repositories.order_repo import OrderRepository
from bot.repositories.package_repo import PackageRepository
from bot.repositories.server_repo import ServerRepository
from bot.repositories.user_repo import UserRepository
from bot.utils.formatter import format_price


def _bar(value: int, max_val: int, width: int = 12) -> str:
    if max_val <= 0:
        return "—"
    filled = int((value / max_val) * width)
    return "▰" * filled + "▱" * (width - filled) + f" {value}"


@admin_required
@log_update
async def stats_dashboard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer("در حال محاسبه...")
    async with db.session() as session:
        now = datetime.now(timezone.utc)
        orders = OrderRepository(session)
        rev_today = await orders.revenue_since(now - timedelta(days=1))
        rev_week = await orders.revenue_window(7)
        rev_month = await orders.revenue_window(30)

        users = UserRepository(session)
        total_users = await users.count()
        new_week = 0  # می‌توان با فیلتر created_at افزود

        active_acc = await AccountRepository(session).count_active()
        expiring = await AccountRepository(session).expiring_within(3)
        clients_per_server = await AccountRepository(session).clients_per_server()
        servers_map = {s.id: s.name for s in await ServerRepository(session).get_all()}

        top_pkgs = await orders.top_packages(5)
        pkg_map = {p.id: p.name for p in await PackageRepository(session).list_all_sorted()}

    lines = [
        t("stats_title"),
        "",
        f"💰 درآمد امروز: {format_price(rev_today)}",
        f"💰 درآمد هفته: {format_price(rev_week)}",
        f"💰 درآمد ماه:  {format_price(rev_month)}",
        "",
        f"👥 کل کاربران: {total_users}",
        f"🆕 جدید هفته: {new_week}",
        "",
        f"📦 اکانت‌های فعال: {active_acc}",
        f"⏳ انقضا در ۳ روز آینده: {len(expiring)}",
        "",
        "🌐 <b>پراکندگی کلاینت‌ها:</b>",
    ]
    max_val = max((c for _, c in clients_per_server), default=1)
    for sid, count in clients_per_server:
        lines.append(f"• {servers_map.get(sid, sid)}: {_bar(count, max_val)}")

    lines.append("")
    lines.append("🏆 <b>پرفروش‌ترین بسته‌ها:</b>")
    for pid, count in top_pkgs:
        lines.append(f"• {pkg_map.get(pid, pid)} — {count} بار")

    await query.edit_message_text("\n".join(lines), parse_mode="HTML")


def build_stats_handlers(app: Application) -> None:
    app.add_handler(CallbackQueryHandler(stats_dashboard, pattern=r"^adm:stt$"))
