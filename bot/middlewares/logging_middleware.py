"""میدل‌ور لاگ گرفتن از تمام آپدیت‌ها."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Coroutine

from loguru import logger
from telegram import Update
from telegram.ext import ContextTypes

HandlerFn = Callable[..., Coroutine[Any, Any, Any]]


def log_update(func: HandlerFn) -> HandlerFn:
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any):
        user = update.effective_user
        chat = update.effective_chat
        text = (
            update.message.text
            if update.message and update.message.text
            else (
                update.callback_query.data
                if update.callback_query
                else "<non-text>"
            )
        )
        logger.debug(
            f"[{func.__name__}] user={user.id if user else '-'} chat={chat.id if chat else '-'} data={text}"
        )
        return await func(update, context, *args, **kwargs)

    return wrapper
