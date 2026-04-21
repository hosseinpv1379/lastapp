"""تمام پیام‌های کاربری ربات (i18n-ready).

برای افزودن زبان جدید کافی است یک دیکشنری دیگر کنار FA/EN تعریف
و در get() انتخاب شود.
"""

from __future__ import annotations

from bot.core.config import get_settings

FA: dict[str, str] = {
    # ───── عمومی ─────
    "welcome": (
        "🤖 <b>به فروشگاه آرمین‌وی‌پی‌ان خوش آمدید!</b>\n\n"
        "از منوی زیر یکی از گزینه‌ها را انتخاب کنید:"
    ),
    "welcome_new": (
        "🎉 ثبت‌نام شما با موفقیت انجام شد، <b>{name}</b>!\n"
        "به آرمین‌وی‌پی‌ان خوش آمدید."
    ),
    "banned": "⛔️ حساب کاربری شما مسدود شده است.",
    "cancelled": "❌ عملیات لغو شد.",
    "unknown_error": "❌ خطایی رخ داد. لطفاً دوباره تلاش کنید.",
    "back": "🔙 بازگشت",
    "cancel": "❌ لغو",
    "confirm": "✅ تأیید",
    "yes": "بله",
    "no": "خیر",
    "invalid_input": "⚠️ ورودی نامعتبر است. دوباره وارد کنید.",
    "rate_limit": "⏳ درخواست‌های شما زیاد شده است. لطفاً کمی صبر کنید.",
    "permission_denied": "⛔️ شما به این بخش دسترسی ندارید.",

    # ───── منوی اصلی ─────
    "menu_shop": "🛒 خرید سرویس",
    "menu_accounts": "📦 سرویس‌های من",
    "menu_wallet": "💳 کیف پول",
    "menu_profile": "👤 پروفایل",
    "menu_referral": "🎁 معرفی دوستان",
    "menu_support": "🎧 پشتیبانی",
    "menu_admin": "🛠 پنل مدیریت",

    # ───── فروشگاه ─────
    "shop_packages_title": "📦 بسته‌های موجود را انتخاب کنید:",
    "shop_no_packages": "در حال حاضر بسته‌ای برای فروش فعال نیست.",
    "shop_select_server": "🌍 سرور موردنظر خود را انتخاب کنید:",
    "shop_no_servers": "در حال حاضر سروری در دسترس نیست.",
    "shop_order_summary": (
        "📝 <b>خلاصه سفارش</b>\n\n"
        "بسته: {package}\n"
        "ترافیک: {traffic} گیگابایت\n"
        "مدت: {days} روز\n"
        "سرور: {server}\n"
        "قیمت نهایی: <b>{price}</b> تومان"
    ),
    "shop_pay_wallet": "💳 پرداخت از کیف پول",
    "shop_pay_card": "🏦 کارت‌به‌کارت",
    "shop_pay_crypto": "🪙 رمزارز",
    "shop_processing": "⏳ در حال ساخت اکانت شما...",
    "shop_success": (
        "✅ <b>اکانت شما آماده است!</b>\n\n"
        "📦 بسته: {package}\n"
        "🌐 سرور: {server}\n"
        "⏰ انقضا: {expire}\n\n"
        "🔗 کانفیگ:\n<code>{config}</code>"
    ),
    "shop_failed": "❌ ساخت اکانت ناموفق بود. مبلغ به کیف پول شما بازگشت.",

    # ───── سرویس‌های من ─────
    "accounts_title": "📦 <b>سرویس‌های من</b>",
    "accounts_empty": "🔭 هنوز هیچ سرویسی خریداری نکرده‌اید.",
    "account_item": (
        "#{id} | {remark}\n"
        "📊 {used}/{total} GB | ⏰ {days_left} روز مانده\n"
        "وضعیت: {status}"
    ),
    "account_detail": (
        "🧾 <b>جزئیات سرویس #{id}</b>\n\n"
        "بسته: {remark}\n"
        "سرور: {server}\n"
        "ترافیک: {used} / {total} GB\n"
        "انقضا: {expire}\n"
        "وضعیت: {status}\n\n"
        "🔗 کانفیگ:\n<code>{config}</code>"
    ),
    "account_renew": "🔄 تمدید",
    "account_show_qr": "🔳 QR Code",
    "account_delete": "🗑 حذف",
    "account_deleted": "🗑 سرویس حذف شد.",
    "account_renew_done": "✅ سرویس شما تمدید شد.",

    # ───── کیف پول ─────
    "wallet_balance": "💳 <b>کیف پول</b>\n\nموجودی فعلی: <b>{balance}</b> تومان",
    "wallet_history": "📜 تاریخچه تراکنش‌ها",
    "wallet_deposit": "➕ افزایش موجودی",
    "wallet_ask_amount": "💰 مبلغ موردنظر برای شارژ را به تومان وارد کنید:",
    "wallet_deposit_pending": (
        "🧾 لطفاً <b>{amount}</b> تومان به کارت زیر واریز کرده و رسید را ارسال کنید:\n"
        "<code>{card}</code>\nبه نام: {holder}"
    ),
    "wallet_no_tx": "تراکنشی ثبت نشده است.",

    # ───── پروفایل ─────
    "profile": (
        "👤 <b>پروفایل</b>\n\n"
        "شناسه: <code>{tg_id}</code>\n"
        "نام: {name}\n"
        "نقش: {role}\n"
        "موجودی: {balance} تومان\n"
        "تعداد سفارش‌ها: {orders}\n"
        "کد معرف: <code>{ref}</code>"
    ),

    # ───── معرفی ─────
    "referral_info": (
        "🎁 <b>سیستم معرفی دوستان</b>\n\n"
        "لینک اختصاصی شما:\n{link}\n\n"
        "تعداد معرفی‌ها: {count}\n"
        "درآمد از معرفی: {earned} تومان\n"
        "درصد پورسانت: {pct}%"
    ),

    # ───── پشتیبانی ─────
    "support_text": "🎧 برای پشتیبانی با {handle} در ارتباط باشید.",

    # ───── ادمین ─────
    "admin_welcome": "🛠 <b>پنل مدیریت</b>\nیک گزینه را انتخاب کنید:",
    "admin_servers": "🌐 مدیریت سرورها",
    "admin_inbounds": "📡 مدیریت Inbound ها",
    "admin_packages": "📦 مدیریت بسته‌ها",
    "admin_users": "👥 مدیریت کاربران",
    "admin_orders": "🧾 مدیریت سفارش‌ها",
    "admin_bulk": "📤 ساخت گروهی اکانت",
    "admin_stats": "📊 آمار",
    "admin_broadcast": "📣 پیام همگانی",

    # سرور
    "srv_list_empty": "سروری ثبت نشده است.",
    "srv_ask_name": "📝 نام سرور را وارد کنید:",
    "srv_ask_host": "🌐 Host یا IP پنل:",
    "srv_ask_port": "🔌 پورت پنل (عدد):",
    "srv_ask_user": "👤 یوزرنیم پنل:",
    "srv_ask_pass": "🔑 پسورد پنل:",
    "srv_ask_path": "📁 مسیر پنل (مثل /panel یا /):",
    "srv_ask_https": "🔐 پنل از HTTPS استفاده می‌کند؟",
    "srv_created": "✅ سرور با موفقیت اضافه شد.",
    "srv_test_ok": "🟢 اتصال موفق — تأخیر: {ms} ms",
    "srv_test_fail": "🔴 اتصال ناموفق: {err}",
    "srv_sync_done": "🔄 {n} inbound از پنل سنک شد.",
    "srv_removed": "🗑 سرور حذف شد.",

    # بسته
    "pkg_ask_name": "📝 نام بسته:",
    "pkg_ask_traffic": "📊 ترافیک (GB):",
    "pkg_ask_duration": "⏰ مدت اعتبار (روز):",
    "pkg_ask_price": "💰 قیمت (تومان):",
    "pkg_ask_reseller_price": "💵 قیمت نمایندگی (یا - برای رد):",
    "pkg_created": "✅ بسته ساخته شد.",
    "pkg_toggled": "🔁 وضعیت بسته تغییر کرد.",

    # ساخت گروهی
    "bulk_ask_inbound": "📡 اینباند موردنظر را انتخاب کنید:",
    "bulk_ask_count": "🔢 تعداد اکانت (1 تا 500):",
    "bulk_ask_prefix": "🔤 پیشوند ایمیل (مثلا: user_):",
    "bulk_ask_traffic": "📊 ترافیک هر اکانت (GB):",
    "bulk_ask_duration": "⏰ مدت اعتبار (روز):",
    "bulk_progress": "⚙️ {done}/{total} اکانت ساخته شد...",
    "bulk_done": "✅ پایان: {ok} موفق | {fail} ناموفق",

    # آمار
    "stats_title": "📊 <b>داشبورد آماری</b>",
}

EN: dict[str, str] = {
    "welcome": "🤖 <b>Welcome to ArminVPN Shop!</b>",
    "cancelled": "❌ Cancelled.",
    "unknown_error": "❌ Something went wrong.",
    "menu_shop": "🛒 Buy Service",
    "menu_accounts": "📦 My Services",
    "menu_wallet": "💳 Wallet",
    "menu_profile": "👤 Profile",
    "menu_referral": "🎁 Referral",
    "menu_support": "🎧 Support",
    "menu_admin": "🛠 Admin",
}


def t(key: str, **kwargs: object) -> str:
    """ترجمه بر اساس زبان انتخابی در env."""
    lang = get_settings().bot_language
    table = FA if lang == "fa" else EN
    text = table.get(key) or FA.get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
