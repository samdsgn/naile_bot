"""FAQ и поддержка."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.keyboards import back_kb, main_menu_kb

logger = logging.getLogger("naile")
router = Router()

FAQ_TEXT = (
    "<b>Частые вопросы</b>\n\n"
    "• <b>Как записаться?</b> Нажмите «Записаться», выберите услугу, дату и время.\n"
    "• <b>Как отменить запись?</b> В разделе «Мои записи» выберите запись и нажмите «Отменить».\n"
    "• <b>За сколько напоминают?</b> За 24 часа и за 2 часа до визита.\n"
    "• <b>Можно ли изменить время?</b> Отмените запись и создайте новую.\n"
    "• <b>Где находится студия?</b> Раздел «Контакты».\n\n"
    "Если вопрос не решён — напишите мастеру в Telegram."
)


@router.callback_query(F.data == "faq")
async def show_faq(cb: CallbackQuery) -> None:
    try:
        await cb.message.edit_text(FAQ_TEXT, reply_markup=back_kb("main_menu"))
    except Exception:
        await cb.message.delete()
        await cb.message.answer(FAQ_TEXT, reply_markup=back_kb("main_menu"))
    await cb.answer()
