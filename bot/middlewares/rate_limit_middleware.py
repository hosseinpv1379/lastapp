"""میدل‌ور Rate Limit (sliding window ساده با Redis INCR)."""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable, Coroutine

from telegram import Update
from telegram.ext import ContextTypes

from bot.core.config import get_settings
from bot.core.redis_client import redis_client
from bot.handlers.messages import t

HandlerFn = Callable[..., Coroutine[Any, Any, Any]]


def rate_limited(func: HandlerFn) -> HandlerFn:
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args: Any, **kwargs: Any):
        user = update.effective_user
        if user is None:
            return await func(update, context, *args, **kwargs)

        limit = get_settings().rate_limit_per_minute
        key = f"rl:{user.id}:{_current_minute_bucket()}"
        count = await redis_client.incr_with_ttl(key, 60)
        if count > limit:
            if update.effective_message:
                await update.effective_message.reply_text(t("rate_limit"))
            return
        return await func(update, context, *args, **kwargs)

    return wrapper


def _current_minute_bucket() -> int:
    import time

    return int(time.time()) // 60
