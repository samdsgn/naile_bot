"""О мастере."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

logger = logging.getLogger("naile")
router = Router()


@router.callback_query(F.data == "about")
async def about(cb: CallbackQuery) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import get_setting
    from bot.keyboards import back_kb

    async with async_session() as session:
        name = await get_setting(session, "about_name") or "Анна"
        experience = await get_setting(session, "about_experience") or "5 лет"
        specialization = await get_setting(session, "about_specialization") or (
            "маникюр, гель-лак, укрепление и дизайн"
        )
        bio = await get_setting(session, "about_bio")

    lines = [
        f"<b>Мастер — {name}</b>",
        f"Опыт: {experience}",
        f"Специализация: {specialization}",
    ]
    if bio:
        lines += ["", bio]

    text = "\n".join(lines)
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from bot.keyboards import back_kb
    MASTER_FILE_ID = "AgACAgQAAxkDAAODauvurGvviYQGI6MzRYhdp07oEW4AAukOaxtT0GVTjaYG5Ii5h1kBAAMCAAN5AAM9BA"
    kb = back_kb()
    try:
        await cb.message.answer_photo(photo=MASTER_FILE_ID, caption=text, reply_markup=kb)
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
