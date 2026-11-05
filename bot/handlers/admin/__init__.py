"""Административная панель NAILÉ — роутер сборки."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.config import settings
from bot.database.models import User
from bot.handlers.admin._shared import is_admin as _is_admin
from bot.handlers.admin.bookings import admin_router as bookings_router
from bot.handlers.admin.clients import admin_router as clients_router
from bot.handlers.admin.gallery import admin_router as gallery_router
from bot.handlers.admin.schedule import admin_router as schedule_router
from bot.handlers.admin.services import admin_router as services_router
from bot.handlers.admin.settings import admin_router as settings_router
from bot.handlers.admin.stats import admin_router as stats_router
from bot.keyboards import admin_kb

logger = logging.getLogger("naile")
router = Router()

# Подключаем модульные роутеры
router.include_router(stats_router)
router.include_router(services_router)
router.include_router(bookings_router)
router.include_router(clients_router)
router.include_router(schedule_router)
router.include_router(settings_router)
router.include_router(gallery_router)


# ---- Точки входа ----


@router.message(Command("admin"))
async def admin_entry(message: Message) -> None:
    from bot.handlers.admin._shared import _get_user
    # For message, we need to get user differently
    from bot.database.engine import async_session
    from bot.database.repository import get_or_create_user
    async with async_session() as session:
        user = await get_or_create_user(session, telegram_id=message.from_user.id, name=message.from_user.full_name or message.from_user.username)
    if not is_admin(user):
        await message.answer("Нет доступа")
        return
    await message.answer("Админ-панель NAILÉ", reply_markup=admin_kb())


@router.callback_query(F.data == "admin")
async def admin_panel(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    await cb.message.edit_text("Админ-панель NAILÉ", reply_markup=admin_kb())
    await cb.answer()
