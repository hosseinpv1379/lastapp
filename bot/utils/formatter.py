"""قالب‌بندی اعداد، تاریخ، سایز و درصد."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal


def format_bytes(n: int | float) -> str:
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def format_gb(n: Decimal | float) -> str:
    return f"{float(n):.2f} GB"


def format_price(amount: Decimal | int | float, currency: str = "تومان") -> str:
    return f"{float(amount):,.0f} {currency}"


def days_left(expire_at: datetime | None) -> int:
    if expire_at is None:
        return 0
    now = datetime.now(timezone.utc)
    delta = expire_at - now
    return max(0, delta.days)


def format_datetime(dt: datetime | None) -> str:
    if dt is None:
        return "—"
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def progress_bar(used: float, total: float, width: int = 10) -> str:
    if total <= 0:
        return "[▱" + "▱" * (width - 1) + "] ∞"
    pct = min(1.0, max(0.0, used / total))
    filled = int(pct * width)
    return "[" + "▰" * filled + "▱" * (width - filled) + f"] {pct * 100:.0f}%"


def qr_png_bytes(data: str) -> bytes:
    """تولید QR بصورت PNG (byte) — بدون وابستگی در محل import."""
    import io

    import qrcode

    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
