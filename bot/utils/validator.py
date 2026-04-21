"""اعتبارسنجی ورودی‌های کاربر."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


DOMAIN_RE = re.compile(
    r"^(?:(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}|"
    r"(?:\d{1,3}\.){3}\d{1,3})$"
)


def validate_host(value: str) -> str:
    value = value.strip().lower()
    if not DOMAIN_RE.match(value):
        raise ValueError("Host یا IP معتبر نیست")
    return value


def validate_port(value: str) -> int:
    try:
        port = int(value.strip())
    except ValueError as e:
        raise ValueError("پورت باید عدد باشد") from e
    if not (1 <= port <= 65535):
        raise ValueError("پورت باید بین 1 تا 65535 باشد")
    return port


def validate_positive_int(value: str, min_val: int = 1, max_val: int | None = None) -> int:
    try:
        n = int(value.strip())
    except ValueError as e:
        raise ValueError("عدد معتبر وارد کنید") from e
    if n < min_val:
        raise ValueError(f"مقدار باید حداقل {min_val} باشد")
    if max_val is not None and n > max_val:
        raise ValueError(f"مقدار نباید بیشتر از {max_val} باشد")
    return n


def validate_decimal(value: str, min_val: float = 0) -> Decimal:
    try:
        d = Decimal(value.strip())
    except (InvalidOperation, ValueError) as e:
        raise ValueError("مقدار عددی معتبر نیست") from e
    if d < Decimal(str(min_val)):
        raise ValueError(f"مقدار باید حداقل {min_val} باشد")
    return d


def sanitize_text(value: str, max_len: int = 255) -> str:
    value = value.strip()
    if len(value) > max_len:
        value = value[:max_len]
    return value
