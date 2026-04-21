"""کیبوردهای مخصوص کاربر عادی."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

from bot.domain.models.account import VpnAccount
from bot.domain.models.package import Package
from bot.domain.models.server import Server
from bot.handlers.messages import t


def main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [t("menu_shop"), t("menu_accounts")],
        [t("menu_wallet"), t("menu_profile")],
        [t("menu_referral"), t("menu_support")],
    ]
    if is_admin:
        rows.append([t("menu_admin")])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def packages_kb(packages: list[Package]) -> InlineKeyboardMarkup:
    rows = []
    for p in packages:
        rows.append(
            [
                InlineKeyboardButton(
                    f"{p.name} — {p.traffic_gb}GB / {p.duration_days}d — {p.price:,.0f} ت",
                    callback_data=f"shop:pkg:{p.id}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(t("back"), callback_data="shop:back")])
    return InlineKeyboardMarkup(rows)


def servers_kb(servers: list[Server], package_id: int) -> InlineKeyboardMarkup:
    rows = []
    for s in servers:
        flag = s.flag_emoji or "🌐"
        label = f"{flag} {s.name}"
        if s.max_clients:
            label += f" ({s.current_clients}/{s.max_clients})"
        rows.append(
            [InlineKeyboardButton(label, callback_data=f"shop:srv:{package_id}:{s.id}")]
        )
    rows.append([InlineKeyboardButton(t("back"), callback_data="shop:back_pkg")])
    return InlineKeyboardMarkup(rows)


def payment_methods_kb(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(t("shop_pay_wallet"), callback_data=f"pay:wallet:{order_id}")],
            [InlineKeyboardButton(t("shop_pay_card"), callback_data=f"pay:card:{order_id}")],
            [InlineKeyboardButton(t("shop_pay_crypto"), callback_data=f"pay:crypto:{order_id}")],
            [InlineKeyboardButton(t("cancel"), callback_data=f"pay:cancel:{order_id}")],
        ]
    )


def account_actions_kb(account: VpnAccount) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(t("account_renew"), callback_data=f"acc:renew:{account.id}"),
                InlineKeyboardButton(t("account_show_qr"), callback_data=f"acc:qr:{account.id}"),
            ],
            [InlineKeyboardButton(t("account_delete"), callback_data=f"acc:del:{account.id}")],
            [InlineKeyboardButton(t("back"), callback_data="acc:list")],
        ]
    )


def wallet_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(t("wallet_deposit"), callback_data="wallet:deposit")],
            [InlineKeyboardButton(t("wallet_history"), callback_data="wallet:history")],
        ]
    )


def paginate_kb(
    prefix: str, page: int, total_pages: int, extra_rows: list[list[InlineKeyboardButton]] | None = None
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = list(extra_rows or [])
    nav: list[InlineKeyboardButton] = []
    if page > 1:
        nav.append(InlineKeyboardButton("◀️", callback_data=f"{prefix}:page:{page - 1}"))
    nav.append(InlineKeyboardButton(f"{page}/{total_pages}", callback_data="noop"))
    if page < total_pages:
        nav.append(InlineKeyboardButton("▶️", callback_data=f"{prefix}:page:{page + 1}"))
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(rows)
