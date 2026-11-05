"""Общие утилиты для админских хендлеров."""

from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import CallbackQuery

from bot.config import settings
from bot.database.engine import async_session
from bot.database.models import User
from bot.database.repository import get_or_create_user

logger = logging.getLogger("naile")

admin_router = Router()


def is_admin(user: User) -> bool:
    return user.is_admin or user.telegram_id == settings.ADMIN_ID


async def _get_user(cb: CallbackQuery) -> User:
    async with async_session() as session:
        return await get_or_create_user(
            session,
            telegram_id=cb.from_user.id,
            name=cb.from_user.full_name or cb.from_user.username,
        )
