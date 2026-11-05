"""Простой rate limiter на уровне middleware."""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = logging.getLogger("naile")


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, max_requests: int = 30, window: int = 60) -> None:
        self.max_requests = max_requests
        self.window = window
        self._hits: dict[int, list[float]] = defaultdict(list)

    async def __call__(self, handler: Callable[[TelegramObject, dict], Awaitable], event: TelegramObject, data: dict) -> None:
        user = getattr(event, "from_user", None)
        if not user:
            return await handler(event, data)

        now = time.time()
        hits = self._hits[user.id]
        hits[:] = [ts for ts in hits if now - ts <= self.window]
        hits.append(now)

        if len(hits) > self.max_requests:
            if isinstance(event, Message):
                await event.answer("Слишком много запросов. Подождите немного 🙏")
            return None
        return await handler(event, data)
