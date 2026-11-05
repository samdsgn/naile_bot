"""Админ: настройки."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from bot.database.engine import async_session
from bot.database.repository import get_setting, set_setting
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import admin_kb, admin_settings_kb
from bot.states.admin import AdminSettingsStates

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_settings")
async def admin_settings(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    async with async_session() as session:
        keys = ["studio_name", "about_name", "about_experience", "about_specialization", "about_bio", "contact_address", "contact_phone", "contact_telegram", "contact_socials", "contact_schedule"]
        values = {k: await get_setting(session, k) for k in keys}
    text = "<b>Настройки</b>\n\n" + "\n".join(f"{k}: {v}" for k, v in values.items())
    await cb.message.edit_text(text, reply_markup=admin_settings_kb())
    await cb.answer()


@admin_router.callback_query(F.data.startswith("admin_settings_key_"))
async def admin_settings_key(cb: CallbackQuery, state) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    key = cb.data.split("_", 3)[-1]
    async with async_session() as session:
        value = await get_setting(session, key)
    await state.set_state(AdminSettingsStates.waiting_value)
    await state.update_data(key=key, old_value=value)
    await cb.message.edit_text(f"Текущее значение: {value}\nВведите новое значение:")
    await cb.answer()


@admin_router.message(AdminSettingsStates.waiting_value)
async def admin_settings_value(message: Message, state) -> None:
    data = await state.get_data()
    key = data["key"]
    value = message.text.strip()
    async with async_session() as session:
        await set_setting(session, key, value)
        await session.commit()
    await state.clear()
    await message.answer("Настройка обновлена ✅", reply_markup=admin_kb())
