"""ابزارهای امنیتی: رمزگذاری Fernet و امضای HMAC برای callback_data."""

from __future__ import annotations

import hashlib
import hmac
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from bot.core.config import get_settings
from bot.core.exceptions import ValidationError


@lru_cache(maxsize=1)
def _fernet() -> Fernet:
    settings = get_settings()
    return Fernet(settings.fernet_key.get_secret_value().encode())


def encrypt(plaintext: str) -> str:
    """رمزگذاری رشته (برای ذخیرهٔ پسورد پنل)."""
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    """رمزگشایی رشتهٔ رمزشده."""
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as e:
        raise ValidationError("رمزگشایی مقدار ناموفق بود.") from e


def sign_payload(payload: str) -> str:
    """امضای HMAC-SHA256 یک payload و برگرداندن به شکل hex کوتاه."""
    secret = get_settings().hmac_secret.get_secret_value().encode()
    return hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()[:12]


def verify_payload(payload: str, signature: str) -> bool:
    """بررسی اعتبار امضای HMAC."""
    expected = sign_payload(payload)
    return hmac.compare_digest(expected, signature)
