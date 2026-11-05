"""Обработчик /start и /demo."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton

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
    from bot.keyboards import main_menu_kb, main_menu_reply_kb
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
    from bot.keyboards import main_menu_kb, main_menu_reply_kb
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
async def text_gallery(message: Message, state) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import list_gallery
    from bot.keyboards import back_kb
    async with async_session() as session:
        items = await list_gallery(session)
    if not items:
        await message.answer("Пока здесь нет работ ✨", reply_markup=back_kb("main_menu"))
        return
    await state.update_data(gallery_items=[item.id for item in items], gallery_index=0)
    item = items[0]
    caption = item.caption or "✨"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="←", callback_data="gallery_prev"),
         InlineKeyboardButton(text="→", callback_data="gallery_next")],
        [InlineKeyboardButton(text="← Назад", callback_data="main_menu")],
    ])
    await message.answer_photo(photo=item.file_id, caption=caption, reply_markup=kb)


@router.message(F.text.contains("мастер"))
async def text_about(message: Message) -> None:
    from bot.keyboards import back_kb
    MASTER_FILE_ID = "AgACAgIAAxkDAAOHauvxROowZmU8btozDCo9wWy4KHAAAuUfaxtnJ2BLnf2SBqDC4CQBAAMCAAN5AAM9BA"
    text = (
        "<b>Мастер — Анна</b>\n"
        "Опыт: 5 лет\n"
        "Специализация: маникюр, гель-лак, укрепление и дизайн\n\n"
        "Привет! Я Анна — мастер маникюра с душой и руками, которые творят чудеса ✨\n"
        "Каждый ноготок для меня — это маленькое произведение искусства.\n"
        "Работаю аккуратно, быстро и с любовью к деталям.\n"
        "Приходи — сделаем твои ручки красивыми! 💅"
    )
    try:
        await message.answer_photo(photo=MASTER_FILE_ID, caption=text, reply_markup=back_kb("main_menu"))
    except Exception:
        await message.answer(text, reply_markup=back_kb("main_menu"))


@router.message(F.text == "📍 Контакты")
async def text_contacts(message: Message) -> None:
    await message.answer("Контакты:\n\n📍 Невский проспект, 28, Санкт-Петербург\n📞 +7 (999) 123-45-67\n🕐 Пн-Вс: 10:00-21:00\n\nЯндекс.Карты: https://yandex.ru/maps")


@router.message(F.text == "📅 Мои записи")
async def text_mybookings(message: Message) -> None:
    from bot.keyboards import main_menu_kb
    from bot.database.engine import async_session
    from bot.database.repository import list_user_bookings, get_or_create_user
    from bot.database.models import Service, BookingStatus
    from bot.styles import header, empty_state
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    import datetime

    async with async_session() as session:
        db_user = await get_or_create_user(session, telegram_id=message.from_user.id, name=message.from_user.full_name or "")
        bookings = await list_user_bookings(session, db_user.id, statuses=[BookingStatus.pending, BookingStatus.confirmed])
        # Eagerly load service titles
        for b in bookings:
            if b.service_id:
                svc = await session.get(Service, b.service_id)
                b._svc_title = svc.title if svc else "Услуга"
            else:
                b._svc_title = "Услуга"

    today = datetime.date.today()
    upcoming = [b for b in bookings if b.booking_date >= today and b.status in (BookingStatus.pending, BookingStatus.confirmed)]
    upcoming.sort(key=lambda b: (b.booking_date, b.start_time))

    if not upcoming:
        text = empty_state("У тебя пока нет предстоящих записей ✨")
        kb = main_menu_kb()
    else:
        lines = [header("Мои записи") + "\n"]
        for b in upcoming:
            emoji = "✅" if b.status.value == "confirmed" else "⏳"
            svc = getattr(b, "_svc_title", "Услуга")
            lines.append(f"{emoji} {svc} — {b.booking_date.strftime('%d.%m')} {b.start_time.strftime('%H:%M')}–{b.end_time.strftime('%H:%M')}")
        text = "\n".join(lines)
        kb_rows = []
        for b in upcoming:
            svc = getattr(b, "_svc_title", "Услуга")
            kb_rows.append([InlineKeyboardButton(text=f"{svc} {b.booking_date.strftime('%d.%m')} {b.start_time.strftime('%H:%M')}", callback_data=f"mybooking_view_{b.id}")])
        kb_rows.append([InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")])
        kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)

    await message.answer(text, reply_markup=kb)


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
    from bot.keyboards import main_menu_kb, main_menu_reply_kb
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
