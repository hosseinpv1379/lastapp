"""مدیریت اتصال async دیتابیس PostgreSQL."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from loguru import logger
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from bot.core.config import get_settings


class Base(DeclarativeBase):
    """کلاس پایه برای تمام مدل‌های ORM."""


class Database:
    """مدیریت چرخهٔ حیات موتور و session factory."""

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    def init(self) -> None:
        settings = get_settings()
        self._engine = create_async_engine(
            settings.database_url,
            pool_size=settings.db_pool_min,
            max_overflow=settings.db_pool_max - settings.db_pool_min,
            pool_pre_ping=True,
            pool_recycle=1800,
            echo=False,
        )
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            expire_on_commit=False,
            autoflush=False,
        )
        logger.info("✅ موتور دیتابیس راه‌اندازی شد")

    async def close(self) -> None:
        if self._engine:
            await self._engine.dispose()
            logger.info("🔒 اتصال دیتابیس بسته شد")

    @property
    def engine(self) -> AsyncEngine:
        if self._engine is None:
            raise RuntimeError("دیتابیس هنوز راه‌اندازی نشده است")
        return self._engine

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """کانتکست async برای دریافت یک session با مدیریت خودکار تراکنش."""
        if self._session_factory is None:
            raise RuntimeError("دیتابیس هنوز راه‌اندازی نشده است")
        async with self._session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()


db = Database()
