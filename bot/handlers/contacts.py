"""Контакты."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

logger = logging.getLogger("naile")
router = Router()


@router.callback_query(F.data == "contacts")
async def contacts(cb: CallbackQuery) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import get_setting
    from bot.keyboards import back_kb

    async with async_session() as session:
        studio_name = await get_setting(session, "studio_name") or "NAILÉ"
        address = await get_setting(session, "contact_address")
        phone = await get_setting(session, "contact_phone")
        telegram = await get_setting(session, "contact_telegram")
        socials = await get_setting(session, "contact_socials")
        schedule = await get_setting(session, "contact_schedule")

    lines = [f"<b>{studio_name}</b>"]
    if address:
        lines += [f"📍 Адрес: {address}"]
    if phone:
        lines += [f"📞 Телефон: {phone}"]
    if telegram:
        lines += [f"✈️ Telegram: {telegram}"]
    if socials:
        lines += [f"🌐 Соцсети: {socials}"]
    if schedule:
        lines += [f"🕒 График: {schedule}"]

    text = "\n".join(lines)
    await cb.message.edit_text(text, reply_markup=back_kb())
    await cb.answer()
