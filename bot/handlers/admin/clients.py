"""Админ: клиенты."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select

from bot.database.engine import async_session
from bot.database.models import User
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import admin_clients_kb
from bot.styles import empty_state

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_clients")
async def admin_clients(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    async with async_session() as session:
        users = await session.execute(select(User).order_by(User.created_at.desc()))
        users = users.scalars().all()
    if not users:
        text = empty_state("Пока нет клиентов")
    else:
        lines = ["<b>Клиенты</b>\n"]
        for u in users[:50]:
            lines.append(f"{u.name or u.telegram_id} (@{u.telegram_id})")
        text = "\n".join(lines)
    await cb.message.edit_text(text, reply_markup=admin_clients_kb())
    await cb.answer()
