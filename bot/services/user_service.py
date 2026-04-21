"""سرویس کاربر: ثبت‌نام، کیف پول، نقش."""

from __future__ import annotations

from decimal import Decimal

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from bot.core.config import get_settings
from bot.core.exceptions import InsufficientBalanceError, NotFoundError
from bot.domain.enums import TransactionType, UserRole
from bot.domain.models.user import User
from bot.repositories.user_repo import UserRepository, WalletTransactionRepository


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.txs = WalletTransactionRepository(session)

    async def ensure_user(
        self,
        telegram_id: int,
        username: str | None,
        full_name: str | None,
        referred_by_code: str | None = None,
    ) -> tuple[User, bool]:
        """کاربر را برمی‌گرداند؛ در صورت نبود ایجاد می‌کند.
        خروجی: (user, is_new)

        برای superadmin ها (هم جدید هم موجود) نقش از env اعمال می‌شود.
        """
        superadmin_ids = set(get_settings().superadmin_ids)
        logger.debug(
            f"ensure_user: telegram_id={telegram_id} superadmin_ids={superadmin_ids}"
        )
        user = await self.users.get_by_telegram_id(telegram_id)
        if user:
            # ارتقای نقش برای superadminها در صورت لزوم
            if telegram_id in superadmin_ids and user.role != UserRole.SUPERADMIN:
                user.role = UserRole.SUPERADMIN
                await self.session.flush()
                logger.info(f"⬆️ کاربر {telegram_id} به SUPERADMIN ارتقا یافت")
            elif telegram_id not in superadmin_ids:
                logger.debug(
                    f"ensure_user: {telegram_id} در SUPERADMIN_IDS نیست → نقش = {user.role.value}"
                )
            # به‌روزرسانی username/full_name در صورت تغییر
            changed = False
            if username and user.username != username:
                user.username = username
                changed = True
            if full_name and user.full_name != full_name:
                user.full_name = full_name
                changed = True
            if changed:
                await self.session.flush()
            return user, False

        referred_by_id: int | None = None
        if referred_by_code:
            referrer = await self.users.get_by_referral_code(referred_by_code)
            if referrer and referrer.telegram_id != telegram_id:
                referred_by_id = referrer.id

        user = await self.users.create_user(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            referred_by_id=referred_by_id,
        )
        if telegram_id in superadmin_ids:
            user.role = UserRole.SUPERADMIN
            await self.session.flush()

        logger.info(f"👤 کاربر جدید ثبت شد: {telegram_id} (role={user.role.value})")
        return user, True

    async def get_or_raise(self, telegram_id: int) -> User:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise NotFoundError("کاربر یافت نشد")
        return user

    async def deposit(
        self, user: User, amount: Decimal, description: str = "شارژ کیف پول",
        ref_id: str | None = None, type_: TransactionType = TransactionType.DEPOSIT,
    ) -> User:
        await self.users.adjust_balance(user, amount)
        await self.txs.log(
            user_id=user.id, amount=amount, type_=type_, description=description, ref_id=ref_id
        )
        return user

    async def deduct(
        self, user: User, amount: Decimal, description: str, ref_id: str | None = None
    ) -> User:
        if user.wallet_balance < amount:
            raise InsufficientBalanceError()
        await self.users.adjust_balance(user, -amount)
        await self.txs.log(
            user_id=user.id,
            amount=-amount,
            type_=TransactionType.PURCHASE,
            description=description,
            ref_id=ref_id,
        )
        return user

    async def set_role(self, user: User, role: UserRole) -> User:
        user.role = role
        await self.session.flush()
        return user

    async def set_banned(self, user: User, banned: bool) -> User:
        user.is_banned = banned
        await self.session.flush()
        return user

    async def apply_referral_commission(self, buyer: User, purchase_amount: Decimal) -> None:
        """در صورت داشتن معرف، درصد کمیسیون به کیف پول معرف واریز می‌شود."""
        if not buyer.referred_by_id:
            return
        pct = Decimal(get_settings().referral_commission_pct) / Decimal(100)
        commission = (purchase_amount * pct).quantize(Decimal("0.01"))
        if commission <= 0:
            return
        referrer = await self.users.get(buyer.referred_by_id)
        if not referrer:
            return
        await self.deposit(
            referrer,
            commission,
            description=f"پورسانت معرفی از کاربر {buyer.telegram_id}",
            type_=TransactionType.REFERRAL,
            ref_id=f"ref:{buyer.id}",
        )
