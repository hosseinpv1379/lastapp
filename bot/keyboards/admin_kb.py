"""کیبوردهای مخصوص ادمین."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from bot.domain.models.package import Package
from bot.domain.models.server import Inbound, Server
from bot.handlers.messages import t


def admin_main() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(t("admin_servers"), callback_data="adm:srv"),
                InlineKeyboardButton(t("admin_inbounds"), callback_data="adm:inb"),
            ],
            [
                InlineKeyboardButton(t("admin_packages"), callback_data="adm:pkg"),
                InlineKeyboardButton(t("admin_users"), callback_data="adm:usr"),
            ],
            [
                InlineKeyboardButton(t("admin_orders"), callback_data="adm:ord"),
                InlineKeyboardButton(t("admin_bulk"), callback_data="adm:blk"),
            ],
            [
                InlineKeyboardButton(t("admin_stats"), callback_data="adm:stt"),
                InlineKeyboardButton(t("admin_broadcast"), callback_data="adm:brd"),
            ],
        ]
    )


def servers_list(servers: list[Server]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for s in servers:
        label = f"{'🟢' if s.is_active else '🔴'} {s.name}"
        rows.append([InlineKeyboardButton(label, callback_data=f"adm:srv:view:{s.id}")])
    rows.append([InlineKeyboardButton("➕ افزودن سرور", callback_data="adm:srv:add")])
    rows.append([InlineKeyboardButton(t("back"), callback_data="adm:home")])
    return InlineKeyboardMarkup(rows)


def server_detail(server: Server) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🧪 تست اتصال", callback_data=f"adm:srv:test:{server.id}"),
                InlineKeyboardButton("🔄 سنک", callback_data=f"adm:srv:sync:{server.id}"),
            ],
            [
                InlineKeyboardButton(
                    "❌ غیرفعال" if server.is_active else "✅ فعال",
                    callback_data=f"adm:srv:toggle:{server.id}",
                ),
                InlineKeyboardButton("✏️ ویرایش", callback_data=f"adm:srv:edit:{server.id}"),
            ],
            [InlineKeyboardButton("🗑 حذف", callback_data=f"adm:srv:del:{server.id}")],
            [InlineKeyboardButton(t("back"), callback_data="adm:srv")],
        ]
    )


def inbounds_list(inbounds: list[Inbound], server_id: int) -> InlineKeyboardMarkup:
    rows = []
    for i in inbounds:
        mark = "🟢" if i.is_active else "🔴"
        rows.append(
            [
                InlineKeyboardButton(
                    f"{mark} {i.protocol}:{i.port} ({i.remark or '-'})",
                    callback_data=f"adm:inb:toggle:{i.id}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(t("back"), callback_data=f"adm:srv:view:{server_id}")])
    return InlineKeyboardMarkup(rows)


def packages_list(packages: list[Package]) -> InlineKeyboardMarkup:
    rows = []
    for p in packages:
        mark = "🟢" if p.is_active else "🔴"
        rows.append(
            [
                InlineKeyboardButton(
                    f"{mark} {p.name} — {p.price:,.0f}ت",
                    callback_data=f"adm:pkg:view:{p.id}",
                )
            ]
        )
    rows.append([InlineKeyboardButton("➕ بسته جدید", callback_data="adm:pkg:add")])
    rows.append([InlineKeyboardButton(t("back"), callback_data="adm:home")])
    return InlineKeyboardMarkup(rows)


def package_detail(p: Package) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "❌ غیرفعال" if p.is_active else "✅ فعال",
                    callback_data=f"adm:pkg:toggle:{p.id}",
                ),
                InlineKeyboardButton("📋 کپی", callback_data=f"adm:pkg:clone:{p.id}"),
            ],
            [InlineKeyboardButton("✏️ ویرایش", callback_data=f"adm:pkg:edit:{p.id}")],
            [InlineKeyboardButton("🗑 حذف", callback_data=f"adm:pkg:del:{p.id}")],
            [InlineKeyboardButton(t("back"), callback_data="adm:pkg")],
        ]
    )


def yes_no(yes_cb: str, no_cb: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(t("yes"), callback_data=yes_cb),
                InlineKeyboardButton(t("no"), callback_data=no_cb),
            ]
        ]
    )


def back(callback: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton(t("back"), callback_data=callback)]])
