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
        maps_url = await get_setting(session, "contact_maps_url")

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
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from bot.keyboards import back_kb
    MAP_FILE_ID = "AgACAgIAAxkDAAOAauvuAAEjT1G18yJaRbCbaqAr95MAA-EfaxtnJ2BLUdKZEPoi2Q8BAAMCAAN4AAM9BA"
    kb_rows = back_kb().inline_keyboard
    if maps_url:
        kb_rows = [[InlineKeyboardButton(text="🗺 Открыть на Яндекс.Картах", url=maps_url)]] + kb_rows
    kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
    try:
        await cb.message.answer_photo(photo=MAP_FILE_ID, caption=text, reply_markup=kb)
        try:
            await cb.message.delete()
        except Exception:
            pass
    except Exception:
        try:
            await cb.message.edit_text(text, reply_markup=kb)
        except Exception:
            await cb.message.answer(text, reply_markup=kb)
    await cb.answer()
