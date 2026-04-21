"""سرویس پرداخت با الگوی Strategy."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.config import get_settings
from bot.domain.enums import PaymentMethod
from bot.domain.models.order import Order
from bot.domain.models.user import User
from bot.services.order_service import OrderService
from bot.services.user_service import UserService


@dataclass
class PaymentInvoice:
    method: PaymentMethod
    amount: Decimal
    instructions: str  # متن برای نمایش به کاربر
    ref_id: str | None = None
    pay_url: str | None = None


@dataclass
class VerifyResult:
    success: bool
    ref_id: str | None = None
    error: str | None = None


class BasePaymentStrategy(ABC):
    method: PaymentMethod

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @abstractmethod
    async def create_invoice(self, order: Order, user: User) -> PaymentInvoice: ...

    @abstractmethod
    async def verify_payment(self, order: Order, ref_id: str | None) -> VerifyResult: ...


class WalletStrategy(BasePaymentStrategy):
    """پرداخت از کیف پول — بی‌درنگ."""

    method = PaymentMethod.WALLET

    async def create_invoice(self, order: Order, user: User) -> PaymentInvoice:
        return PaymentInvoice(
            method=self.method,
            amount=order.amount_paid,
            instructions=f"مبلغ {order.amount_paid} تومان از کیف پول شما کسر خواهد شد.",
        )

    async def verify_payment(self, order: Order, ref_id: str | None) -> VerifyResult:
        users = UserService(self.session)
        orders = OrderService(self.session)
        user = await users.users.get(order.user_id)
        if not user:
            return VerifyResult(success=False, error="کاربر یافت نشد")
        try:
            await users.deduct(
                user,
                order.amount_paid,
                description=f"خرید سفارش #{order.id}",
                ref_id=f"order:{order.id}",
            )
        except Exception as e:  # noqa: BLE001
            return VerifyResult(success=False, error=str(e))
        await orders.mark_paid(order, self.method, ref_id=f"wallet:{user.id}")
        await users.apply_referral_commission(user, order.amount_paid)
        return VerifyResult(success=True, ref_id=f"wallet:{user.id}")


class CardToCardStrategy(BasePaymentStrategy):
    """انتقال کارت‌به‌کارت با تأیید دستی ادمین."""

    method = PaymentMethod.CARD

    async def create_invoice(self, order: Order, user: User) -> PaymentInvoice:
        s = get_settings()
        text = (
            f"💳 مبلغ <b>{order.amount_paid}</b> تومان را به کارت زیر واریز کنید:\n"
            f"<code>{s.card_number}</code>\n"
            f"به نام: {s.card_holder}\n\n"
            "پس از پرداخت، تصویر رسید را از همین پیام ارسال کنید تا ادمین تأیید کند."
        )
        return PaymentInvoice(method=self.method, amount=order.amount_paid, instructions=text)

    async def verify_payment(self, order: Order, ref_id: str | None) -> VerifyResult:
        # تأیید نهایی از طریق حاندلر ادمین انجام می‌گیرد
        return VerifyResult(success=False, error="در انتظار تأیید ادمین")


class CryptoStrategy(BasePaymentStrategy):
    """پرداخت رمزارزی — placeholder برای OxaPay/NowPayments/Cryptomus."""

    method = PaymentMethod.CRYPTO

    async def create_invoice(self, order: Order, user: User) -> PaymentInvoice:
        provider = get_settings().crypto_provider
        text = (
            f"🪙 پرداخت رمزارزی ({provider}):\n"
            f"مبلغ {order.amount_paid} تومان معادل ارز دیجیتال.\n"
            "این قابلیت نیاز به پیکربندی API provider دارد."
        )
        return PaymentInvoice(
            method=self.method,
            amount=order.amount_paid,
            instructions=text,
            pay_url=None,
        )

    async def verify_payment(self, order: Order, ref_id: str | None) -> VerifyResult:
        return VerifyResult(success=False, error="verify_crypto not implemented")


class PaymentService:
    """Facade برای انتخاب استراتژی بر اساس روش پرداخت."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self._strategies: dict[PaymentMethod, BasePaymentStrategy] = {
            PaymentMethod.WALLET: WalletStrategy(session),
            PaymentMethod.CARD: CardToCardStrategy(session),
            PaymentMethod.CRYPTO: CryptoStrategy(session),
        }

    def strategy(self, method: PaymentMethod) -> BasePaymentStrategy:
        if method not in self._strategies:
            raise ValueError(f"unsupported payment method: {method}")
        return self._strategies[method]

    async def create_invoice(
        self, order: Order, user: User, method: PaymentMethod
    ) -> PaymentInvoice:
        return await self.strategy(method).create_invoice(order, user)

    async def verify(
        self, order: Order, method: PaymentMethod, ref_id: str | None = None
    ) -> VerifyResult:
        return await self.strategy(method).verify_payment(order, ref_id)
