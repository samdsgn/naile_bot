"""Обработчик /start и /demo."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.config import settings
from bot.styles import header

logger = logging.getLogger("naile")
router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    text = (
        header(f"{settings.STUDIO_NAME} STUDIO")
        + "\n\n"
        + "Красота начинается с деталей ✨\n\n"
        + "Рады видеть тебя!\n\n"
        + "Здесь можно выбрать услугу, познакомиться с работами мастера "
        + "и записаться на удобное время."
    )
    from bot.keyboards import main_menu_kb
    LOGO_FILE_ID = "AgACAgIAAxkDAAN5auvs5qsoGnj-lXwgqQE3EHeW1xgAAtsfaxtnJ2BLEwpgrx9tWdgBAAMCAAN3AAM9BA"
    try:
        await message.answer_photo(photo=LOGO_FILE_ID, caption=text, reply_markup=main_menu_kb())
    except Exception:
        await message.answer(text, reply_markup=main_menu_kb())


@router.message(Command("demo"))
async def cmd_demo(message: Message) -> None:
    text = (
        header("Демонстрационный режим NAILÉ")
        + "\n\n"
        "Этот бот умеет:\n"
        "• Показывать каталог услуг и цены\n"
        "• Записывать на удобное время через FSM\n"
        "• Отменять и просматривать записи в личном кабинете\n"
        "• Напоминать за 24 часа и за 2 часа до визита\n"
        "• Давать админ-панель: статистику, записи, услуги, расписание, галерею\n\n"
        "Демо-данные уже добавлены в базу.\n"
        "Для админки используйте /admin.\n"
        "Для запуска реального бота — настройте .env и запустите контейнер."
    )
    from bot.keyboards import main_menu_kb

    await message.answer(text, reply_markup=main_menu_kb())


@router.callback_query(F.data == "main_menu")
async def main_menu(cb: CallbackQuery) -> None:
    text = (
        header(f"{settings.STUDIO_NAME} STUDIO")
        + "\n\n"
        + "Красота начинается с деталей ✨\n\n"
        + "Рады видеть тебя!\n\n"
        + "Здесь можно выбрать услугу, познакомиться с работами мастера "
        + "и записаться на удобное время."
    )
    from bot.keyboards import main_menu_kb
    from aiogram.types import ReplyKeyboardRemove
    LOGO_FILE_ID = "AgACAgIAAxkDAAN5auvs5qsoGnj-lXwgqQE3EHeW1xgAAtsfaxtnJ2BLEwpgrx9tWdgBAAMCAAN3AAM9BA"
    try:
        await cb.message.answer_photo(photo=LOGO_FILE_ID, caption=text, reply_markup=main_menu_kb())
        # Remove any leftover ReplyKeyboard
        await cb.message.answer(" ", reply_markup=ReplyKeyboardRemove())
        try:
            await cb.message.delete()
        except Exception:
            pass
    except Exception:
        try:
            await cb.message.edit_text(text, reply_markup=main_menu_kb())
        except Exception:
            await cb.message.answer(text, reply_markup=main_menu_kb())
    await cb.answer()
