"""Middleware авторизации и подгрузки пользователя."""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject, CallbackQuery

from bot.database.engine import async_session
from bot.database.repository import get_or_create_user

logger = logging.getLogger("naile")


class AuthMiddleware(BaseMiddleware):
    """Автоматически создаёт/подгружает пользователя из БД."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user_obj = None
        if isinstance(event, (Message, CallbackQuery)):
            tg_user = event.from_user
            if tg_user:
                async with async_session() as session:
                    user_obj = await get_or_create_user(
                        session,
                        telegram_id=tg_user.id,
                        name=tg_user.full_name or tg_user.username,
                    )
                data["user"] = user_obj
        return await handler(event, data)
