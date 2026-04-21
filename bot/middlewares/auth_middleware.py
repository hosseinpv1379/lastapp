"""میدل‌ور احراز هویت و بررسی نقش."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Coroutine

from telegram import Update
from telegram.ext import ContextTypes

from bot.core.database import db
from bot.core.exceptions import PermissionDeniedError
from bot.domain.enums import UserRole
from bot.handlers.messages import t
from bot.services.user_service import UserService


HandlerFn = Callable[..., Coroutine[Any, Any, Any]]
ADMIN_ROLES = {UserRole.ADMIN, UserRole.SUPERADMIN}


async def _get_db_user(telegram_id: int, username: str | None, full_name: str | None):
    async with db.session() as session:
        service = UserService(session)
        user, _ = await service.ensure_user(telegram_id, username, full_name)
        return user


def auth_required(func: HandlerFn) -> HandlerFn:
    """تضمین می‌کند کاربر در DB وجود دارد و ban نیست."""

    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any):
        tg_user = update.effective_user
        if tg_user is None:
            return
        user = await _get_db_user(
            tg_user.id, tg_user.username, tg_user.full_name
        )
        if user.is_banned:
            if update.effective_message:
                await update.effective_message.reply_text(t("banned"))
            return
        context.user_data["db_user"] = user  # type: ignore[union-attr]
        return await func(update, context, *args, **kwargs)

    return wrapper


def admin_required(func: HandlerFn) -> HandlerFn:
    """فقط ادمین‌ها عبور می‌کنند."""

    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any):
        tg_user = update.effective_user
        if tg_user is None:
            return
        user = await _get_db_user(tg_user.id, tg_user.username, tg_user.full_name)
        if user.role not in ADMIN_ROLES:
            if update.effective_message:
                await update.effective_message.reply_text(t("permission_denied"))
            raise PermissionDeniedError()
        context.user_data["db_user"] = user  # type: ignore[union-attr]
        return await func(update, context, *args, **kwargs)

    return wrapper


def superadmin_required(func: HandlerFn) -> HandlerFn:
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any):
        tg_user = update.effective_user
        if tg_user is None:
            return
        user = await _get_db_user(tg_user.id, tg_user.username, tg_user.full_name)
        if user.role != UserRole.SUPERADMIN:
            if update.effective_message:
                await update.effective_message.reply_text(t("permission_denied"))
            return
        context.user_data["db_user"] = user  # type: ignore[union-attr]
        return await func(update, context, *args, **kwargs)

    return wrapper
