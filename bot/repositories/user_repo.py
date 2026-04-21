"""Repository های مربوط به کاربر و کیف پول."""

from __future__ import annotations

import secrets
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, or_, select

from bot.domain.enums import TransactionType, UserRole
from bot.domain.models.user import User, WalletTransaction
from bot.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        return await self.find_one(telegram_id=telegram_id)

    async def get_by_referral_code(self, code: str) -> User | None:
        return await self.find_one(referral_code=code)

    async def search(self, query: str, limit: int = 20) -> list[User]:
        """جستجوی کاربر بر اساس username / full_name / telegram_id."""
        stmt = select(User)
        q = query.strip().lstrip("@")
        if q.isdigit():
            stmt = stmt.where(User.telegram_id == int(q))
        else:
            like = f"%{q}%"
            stmt = stmt.where(or_(User.username.ilike(like), User.full_name.ilike(like)))
        result = await self.session.execute(stmt.limit(limit))
        return list(result.scalars().all())

    async def create_user(
        self,
        telegram_id: int,
        username: str | None,
        full_name: str | None,
        referred_by_id: int | None = None,
    ) -> User:
        code = self._generate_referral_code()
        while await self.get_by_referral_code(code) is not None:
            code = self._generate_referral_code()
        return await self.create(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            referral_code=code,
            referred_by_id=referred_by_id,
            role=UserRole.USER,
        )

    async def adjust_balance(self, user: User, delta: Decimal) -> User:
        user.wallet_balance = (user.wallet_balance or Decimal("0")) + delta
        await self.session.flush()
        return user

    async def count_by_role(self, role: UserRole) -> int:
        return await self.count(role=role)

    async def get_admins(self) -> list[User]:
        stmt = select(User).where(
            User.role.in_([UserRole.ADMIN, UserRole.SUPERADMIN, UserRole.RESELLER])
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    def _generate_referral_code() -> str:
        return secrets.token_urlsafe(6)[:8].upper().replace("_", "X").replace("-", "Y")


class WalletTransactionRepository(BaseRepository[WalletTransaction]):
    model = WalletTransaction

    async def log(
        self,
        user_id: int,
        amount: Decimal,
        type_: TransactionType,
        description: str | None = None,
        ref_id: str | None = None,
    ) -> WalletTransaction:
        return await self.create(
            user_id=user_id,
            amount=amount,
            type=type_,
            description=description,
            ref_id=ref_id,
        )

    async def list_for_user(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> list[WalletTransaction]:
        stmt = (
            select(WalletTransaction)
            .where(WalletTransaction.user_id == user_id)
            .order_by(desc(WalletTransaction.created_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def sum_by_type(self, user_id: int, type_: TransactionType) -> Decimal:
        from sqlalchemy import func

        stmt = select(func.coalesce(func.sum(WalletTransaction.amount), 0)).where(
            WalletTransaction.user_id == user_id, WalletTransaction.type == type_
        )
        result = await self.session.execute(stmt)
        return Decimal(str(result.scalar_one()))

    async def filter_admin(self, **kwargs: Any) -> list[WalletTransaction]:
        return await self.find_by(**kwargs)
