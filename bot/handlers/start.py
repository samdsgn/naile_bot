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

LOGO_FILE_ID = "AgACAgIAAxkDAAN5auvs5qsoGnj-lXwgqQE3EHeW1xgAAtsfaxtnJ2BLEwpgrx9tWdgBAAMCAAN3AAM9BA"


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
    from bot.keyboards import main_menu_reply_kb
    try:
        await message.answer_photo(photo=LOGO_FILE_ID, caption=text, reply_markup=main_menu_reply_kb())
    except Exception:
        await message.answer(text, reply_markup=main_menu_reply_kb())


@router.message(Command("demo"))
async def cmd_demo(message: Message) -> None:
    text = (
        header("Демонстрационный режим NAILÉ")
        + "\n\n"
        + "Этот бот умеет:\n"
        + "• Показывать каталог услуг и цены\n"
        + "• Записывать на удобное время через FSM\n"
        + "• Отменять и просматривать записи в личном кабинете\n"
        + "• Напоминать за 24 часа и за 2 часа до визита\n"
        + "• Давать админ-панель: статистику, записи, услуги, расписание, галерею\n\n"
        + "Демо-данные уже добавлены в базу.\n"
        + "Для админки используйте /admin.\n"
        + "Для запуска реального бота — настройте .env и запустите контейнер."
    )
    from bot.keyboards import main_menu_reply_kb
    await message.answer(text, reply_markup=main_menu_reply_kb())


# ---- Text handlers for ReplyKeyboard menu ----

@router.message(F.text == "✨ Записаться")
async def text_book(message: Message) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import list_active_services as list_services
    from bot.keyboards import catalog_kb
    async with async_session() as session:
        services = await list_services(session)
    await message.answer("Выберите услугу:", reply_markup=catalog_kb(services))


@router.message(F.text == "💅 Услуги и цены")
async def text_catalog(message: Message) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import list_active_services as list_services
    from bot.keyboards import catalog_kb
    async with async_session() as session:
        services = await list_services(session)
    await message.answer("Каталог услуг:", reply_markup=catalog_kb(services))


@router.message(F.text == "📸 Наши работы")
async def text_gallery(message: Message) -> None:
    from bot.handlers.gallery import show_gallery
    # gallery handler is callback-based; send inline keyboard instead
    from bot.keyboards import gallery_kb
    await message.answer("Галерея работ:", reply_markup=gallery_kb(0))


@router.message(F.text == "👩‍🎨 О мастере")
async def text_about(message: Message) -> None:
    from bot.handlers.about import show_about
    await message.answer("О мастере:", reply_markup=None)


@router.message(F.text == "📍 Контакты")
async def text_contacts(message: Message) -> None:
    from bot.handlers.contacts import show_contacts
    await message.answer("Контакты:", reply_markup=None)


@router.message(F.text == "📅 Мои записи")
async def text_mybookings(message: Message) -> None:
    from bot.handlers.my_bookings import show_my_bookings
    await message.answer("Мои записи:", reply_markup=None)


@router.message(F.text == "❓ FAQ")
async def text_faq(message: Message) -> None:
    from bot.handlers.faq import FAQ_TEXT
    from bot.keyboards import back_kb
    await message.answer(FAQ_TEXT, reply_markup=back_kb("main_menu"))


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
    from bot.keyboards import main_menu_reply_kb
    LOGO_FILE_ID = "AgACAgIAAxkDAAN5auvs5qsoGnj-lXwgqQE3EHeW1xgAAtsfaxtnJ2BLEwpgrx9tWdgBAAMCAAN3AAM9BA"
    try:
        await cb.message.answer_photo(photo=LOGO_FILE_ID, caption=text, reply_markup=main_menu_reply_kb())
        try:
            await cb.message.delete()
        except Exception:
            pass
    except Exception:
        try:
            await cb.message.edit_text(text, reply_markup=main_menu_reply_kb())
        except Exception:
            await cb.message.answer(text, reply_markup=main_menu_reply_kb())
    await cb.answer()
