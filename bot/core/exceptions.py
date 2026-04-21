"""سلسله مراتب استثناهای دامنهٔ پروژه."""

from __future__ import annotations


class ArminBotError(Exception):
    """استثنای پایه برای تمام خطاهای پروژه."""

    default_message: str = "خطای ناشناخته‌ای رخ داده است."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.default_message)
        self.message = message or self.default_message


# ───── Domain ─────
class NotFoundError(ArminBotError):
    default_message = "موردی با این مشخصات یافت نشد."


class AlreadyExistsError(ArminBotError):
    default_message = "این مورد از قبل وجود دارد."


class ValidationError(ArminBotError):
    default_message = "ورودی نامعتبر است."


class PermissionDeniedError(ArminBotError):
    default_message = "شما اجازهٔ این عملیات را ندارید."


class InsufficientBalanceError(ArminBotError):
    default_message = "موجودی کیف پول کافی نیست."


# ───── Panel / API ─────
class PanelAPIError(ArminBotError):
    default_message = "خطا در ارتباط با پنل."


class PanelAuthError(PanelAPIError):
    default_message = "احراز هویت با پنل ناموفق بود."


class PanelTimeoutError(PanelAPIError):
    default_message = "پنل در زمان مقرر پاسخ نداد."


# ───── Payment ─────
class PaymentError(ArminBotError):
    default_message = "خطا در پردازش پرداخت."


class PaymentVerificationError(PaymentError):
    default_message = "پرداخت تایید نشد."


# ───── Rate limit ─────
class RateLimitError(ArminBotError):
    default_message = "تعداد درخواست شما بیش از حد مجاز است."
