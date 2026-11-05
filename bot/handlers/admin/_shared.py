"""Общие утилиты для админских хендлеров."""

from __future__ import annotations

from aiogram import Router

from bot.config import settings
from bot.database.models import User

logger = __name__.rsplit(".", 1)[-1]

admin_router = Router()


def is_admin(user: User) -> bool:
    return user.is_admin or user.telegram_id == settings.ADMIN_ID
