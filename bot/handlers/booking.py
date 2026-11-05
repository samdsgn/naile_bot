"""Запись на услугу — FSM сценарий."""

from __future__ import annotations

import datetime
import logging
import re

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Contact, Message

from bot.database.engine import async_session
from bot.database.models import BookingStatus
from bot.database.repository import (
    get_or_create_user,
    get_service,
    list_active_services,
)
from bot.keyboards import (
    booking_confirm_kb,
    booking_dates_kb,
    booking_phone_kb,
    booking_services_kb,
    booking_times_kb,
    booking_back_kb,
    back_kb,
    main_menu_kb,
)
from aiogram.types import InlineKeyboardMarkup
from bot.services.booking_flow import (
    create_booking,
    get_available_dates,
    get_available_times,
    is_slot_free,
)
from bot.states.booking import BookingStates

logger = logging.getLogger("naile")
router = Router()


def _weekday_name(d: datetime.date) -> str:
    weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    months = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
    return f"{weekdays[d.weekday()]}, {d.day} {months[d.month - 1]}"


# ---- Начало записи ----


@router.callback_query(F.data == "book")
async def start_booking(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    user_tg = cb.from_user
    # Предзаполняем имя и телефон из профиля пользователя
    name = user_tg.full_name or user_tg.username
    phone = None
    async with async_session() as session:
        from bot.database.repository import get_or_create_user
        db_user = await get_or_create_user(session, telegram_id=user_tg.id, name=user_tg.full_name or user_tg.username)
        if db_user.name:
            name = db_user.name
        if db_user.phone:
            phone = db_user.phone
        services = await list_active_services(session)
    if not services:
        try:
            await cb.message.edit_text("Пока нет доступных услуг 💅", reply_markup=main_menu_kb())
        except Exception:
            try:
                await cb.message.delete()
            except Exception:
                pass
            await cb.message.answer("Пока нет доступных услуг 💅", reply_markup=main_menu_kb())
        await cb.answer()
        return
    await state.set_state(BookingStates.choosing_service)
    await state.update_data(service_id=None, date=None, start_time=None, end_time=None, name=name, phone=phone)
    try:
        await cb.message.edit_text("Выбери услугу:", reply_markup=booking_services_kb(services))
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer("Выбери услугу:", reply_markup=booking_services_kb(services))
    await cb.answer()


@router.callback_query(F.data.startswith("book_svc_"))
async def start_booking_from_service(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    service_id = int(cb.data.split("_")[-1])
    user_tg = cb.from_user
    name = user_tg.full_name or user_tg.username
    phone = None
    async with async_session() as session:
        service = await get_service(session, service_id)
        if not service or not service.is_active:
            await cb.answer("Услуга не найдена", show_alert=True)
            return
        from bot.database.repository import get_or_create_user
        db_user = await get_or_create_user(session, telegram_id=user_tg.id, name=user_tg.full_name or user_tg.username)
        if db_user.name:
            name = db_user.name
        if db_user.phone:
            phone = db_user.phone
    await state.update_data(service_id=service_id, name=name, phone=phone)
    await state.set_state(BookingStates.choosing_date)
    async with async_session() as session:
        dates = await get_available_dates(session)
    if not dates:
        try:
            await cb.message.edit_text("Нет доступных дат. Попробуй позже.", reply_markup=back_kb("main_menu"))
        except Exception:
            try:
                await cb.message.delete()
            except Exception:
                pass
            await cb.message.answer("Нет доступных дат. Попробуй позже.", reply_markup=back_kb("main_menu"))
        await cb.answer()
        return
    text = f"<b>{service.title}</b>\nВыбери дату:"
    kb = booking_dates_kb([(_weekday_name(d), d.isoformat()) for d in dates])
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer(text, reply_markup=kb)
    await cb.answer()


# ---- Выбор услуги ----


@router.callback_query(F.data.startswith("bsvc_"))
async def choose_service(cb: CallbackQuery, state: FSMContext) -> None:
    service_id = int(cb.data.split("_")[1])
    async with async_session() as session:
        service = await get_service(session, service_id)
    if not service:
        await cb.answer("Услуга не найдена", show_alert=True)
        return
    await state.update_data(service_id=service_id)
    await state.set_state(BookingStates.choosing_date)
    async with async_session() as session:
        dates = await get_available_dates(session)
    if not dates:
        await cb.message.edit_text(
            "Нет доступных дат. Попробуй позже.", reply_markup=back_kb("main_menu")
        )
        await cb.answer()
        return
    kb = booking_dates_kb([(_weekday_name(d), d.isoformat()) for d in dates])
    from aiogram.types import InlineKeyboardMarkup
    rows = kb.inline_keyboard + booking_back_kb("booking_service").inline_keyboard
    await cb.message.edit_text(
        f"<b>{service.title}</b>\nВыбери дату:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await cb.answer()


# ---- Выбор даты ----


@router.callback_query(F.data.startswith("bdate_"))
async def choose_date(cb: CallbackQuery, state: FSMContext) -> None:
    date_str = cb.data.split("_", 1)[1]
    try:
        booking_date = datetime.date.fromisoformat(date_str)
    except ValueError:
        await cb.answer("Некорректная дата", show_alert=True)
        return
    data = await state.get_data()
    service_id = data.get("service_id")
    if not service_id:
        await cb.answer("Сначала выбери услугу", show_alert=True)
        return
    async with async_session() as session:
        service = await get_service(session, service_id)
    if not service:
        await cb.answer("Услуга не найдена", show_alert=True)
        return
    times = await get_available_times(session, booking_date, service.duration)
    if not times:
        await cb.answer("На эту дату нет свободного времени", show_alert=True)
        return
    await state.update_data(date=booking_date.isoformat())
    await state.set_state(BookingStates.choosing_time)
    labels = [f"{s.strftime('%H:%M')}–{e.strftime('%H:%M')}" for s, e in times]
    kb = booking_times_kb(list(zip(labels, [f"{s.isoformat()}|{e.isoformat()}" for s, e in times])))
    await cb.message.edit_text(
        f"<b>{service.title}</b>\nДата: {_weekday_name(booking_date)}\nВыбери время:", reply_markup=kb)
    await cb.answer()


# ---- Выбор времени ----


@router.callback_query(F.data.startswith("btime_"))
async def choose_time(cb: CallbackQuery, state: FSMContext) -> None:
    value = cb.data.split("_", 1)[1]
    try:
        start_str, end_str = value.split("|")
        start_time = datetime.time.fromisoformat(start_str)
        end_time = datetime.time.fromisoformat(end_str)
    except ValueError:
        await cb.answer("Некорректное время", show_alert=True)
        return
    data = await state.get_data()
    date_str = data.get("date")
    service_id = data.get("service_id")
    if not date_str or not service_id:
        await cb.answer("Сначала выбери дату и услугу", show_alert=True)
        return
    # повторная проверка слота
    async with async_session() as session:
        if not await is_slot_free(session, datetime.date.fromisoformat(date_str), start_time, end_time):
            await cb.answer("Этот слот уже занят, выбери другое время", show_alert=True)
            return
    await state.update_data(start_time=start_time.isoformat(), end_time=end_time.isoformat())
    data = await state.get_data()
    if data.get("name") and data.get("phone"):
        # Имя и телефон уже есть — сразу к подтверждению
        await state.set_state(BookingStates.confirming)
        # Показываем подтверждение
        service_id = data.get("service_id")
        date_str = data.get("date")
        name = data.get("name")
        phone = data.get("phone")
        async with async_session() as session:
            service = await get_service(session, service_id) if service_id else None
        text = (
            f"<b>Проверьте данные:</b>\n\n"
            f"Услуга: {service.title if service else service_id}\n"
            f"Дата: {date_str}\n"
            f"Время: {start_time.strftime('%H:%M')}–{end_time.strftime('%H:%M')}\n"
            f"Имя: {name}\n"
            f"Телефон: {phone}\n\n"
            "Нажмите «Подтвердить» для записи."
        )
        from bot.keyboards import booking_confirm_kb
        await cb.message.edit_text(text, reply_markup=booking_confirm_kb())
        await cb.answer()
        return
    await state.set_state(BookingStates.entering_name)
    await cb.message.edit_text(
        "Введите ваше имя:", reply_markup=booking_back_kb("booking_date")
    )
    await cb.answer()


# ---- Имя ----


@router.message(BookingStates.entering_name)
async def enter_name(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    if data.get("name"):
        # Имя уже заполнено — переходим к телефону
        await state.set_state(BookingStates.entering_phone)
        from bot.keyboards import booking_phone_kb
        if data.get("phone"):
            # Телефон тоже есть — сразу к подтверждению
            await _finish_phone(message, state, data["phone"])
            return
        await message.answer(
            f"Имя: {data['name']}\nКак с вами связаться? Выберите способ:",
            reply_markup=booking_phone_kb(),
        )
        return
    name = message.text.strip() if message.text else ""
    if not name or len(name) < 2:
        await message.answer("Имя слишком короткое, попробуй ещё раз.")
        return
    await state.update_data(name=name)
    data = await state.get_data()
    if data.get("phone"):
        await _finish_phone(message, state, data["phone"])
        return
    await state.set_state(BookingStates.entering_phone)
    await message.answer(
        "Как с вами связаться? Выберите способ:", reply_markup=booking_phone_kb()
    )


@router.message(BookingStates.entering_phone, F.text == "✖ Отменить")
async def cancel_via_text(message: Message, state: FSMContext) -> None:
    await state.clear()
    from bot.keyboards import main_menu_kb
    await message.answer("Запись отменена. Если передумаешь — я всегда здесь ✨", reply_markup=main_menu_kb())
    # Remove reply keyboard
    from aiogram.types import ReplyKeyboardRemove
    await message.answer(" ", reply_markup=ReplyKeyboardRemove())


@router.callback_query(F.data == "booking_send_contact")
async def request_contact(cb: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BookingStates.entering_phone)
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Отправить номер", request_contact=True)],
            [KeyboardButton(text="✖ Отменить")],
            [KeyboardButton(text="✨ Записаться"), KeyboardButton(text="💅 Услуги и цены")],
            [KeyboardButton(text="📸 Наши работы"), KeyboardButton(text="👩‍🎨 О мастере")],
            [KeyboardButton(text="📍 Контакты"), KeyboardButton(text="📅 Мои записи")],
            [KeyboardButton(text="❓ FAQ"), KeyboardButton(text="🏠 Главное меню")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await cb.message.answer("Нажмите кнопку ниже, чтобы отправить контакт:", reply_markup=kb)
    await cb.answer()


@router.message(BookingStates.entering_phone, F.text)
async def process_phone_text(message: Message, state: FSMContext) -> None:
    text = message.text
    if text == "✖ Отменить":
        await state.clear()
        from aiogram.types import ReplyKeyboardRemove
        await message.answer("Запись отменена.", reply_markup=ReplyKeyboardRemove())
        return
    # For any other text (menu buttons), clear state and show main menu
    await state.clear()
    from aiogram.types import ReplyKeyboardRemove
    from bot.keyboards import main_menu_kb
    await message.answer("Главное меню:", reply_markup=ReplyKeyboardRemove())
    await message.answer("Выберите действие:", reply_markup=main_menu_kb())

@router.message(BookingStates.entering_phone, F.contact)
async def process_contact(message: Message, state: FSMContext) -> None:
    contact: Contact = message.contact
    phone = contact.phone_number
    await _finish_phone(message, state, phone)


@router.callback_query(F.data == "booking_enter_phone")
async def enter_phone_manual(cb: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BookingStates.entering_phone)
    await cb.message.answer("Введите номер телефона в формате +7XXX...:", reply_markup=back_kb("booking_date"))
    await cb.answer()


@router.message(BookingStates.entering_phone)
async def process_phone(message: Message, state: FSMContext) -> None:
    phone = message.text.strip() if message.text else ""
    if not _valid_phone(phone):
        await message.answer("Неверный формат. Введите номер в формате +7XXX...")
        return
    await _finish_phone(message, state, phone)


async def _finish_phone(message: Message, state: FSMContext, phone: str) -> None:
    await state.update_data(phone=phone)
    data = await state.get_data()
    service_id = data.get("service_id")
    date_str = data.get("date")
    start_str = data.get("start_time")
    end_str = data.get("end_time")
    name = data.get("name")
    async with async_session() as session:
        service = await get_service(session, service_id) if service_id else None
    text = (
        f"<b>Проверьте данные:</b>\n\n"
        f"Услуга: {service.title if service else service_id}\n"
        f"Дата: {date_str}\n"
        f"Время: {start_str}–{end_str}\n"
        f"Имя: {name}\n"
        f"Телефон: {phone}\n\n"
        "Нажмите «Подтвердить» для записи."
    )
    await state.set_state(BookingStates.confirming)
    from bot.keyboards import booking_confirm_kb
    await message.answer(text, reply_markup=booking_confirm_kb())



# ---- Подтверждение ----


@router.callback_query(F.data == "booking_confirm")
async def confirm_booking(cb: CallbackQuery, state: FSMContext) -> None:
    user_tg = cb.from_user
    data = await state.get_data()
    service_id = data.get("service_id")
    date_str = data.get("date")
    start_str = data.get("start_time")
    end_str = data.get("end_time")
    name = data.get("name")
    phone = data.get("phone")
    if not all([service_id, date_str, start_str, end_str, name, phone]):
        await cb.answer("Данные неполные, начните заново", show_alert=True)
        await state.clear()
        return
    booking_date = datetime.date.fromisoformat(date_str)
    start_time = datetime.time.fromisoformat(start_str)
    end_time = datetime.time.fromisoformat(end_str)
    async with async_session() as session:
        async with session.begin():
            if not await is_slot_free(session, booking_date, start_time, end_time):
                await cb.answer("К сожалению, этот слот только что заняли. Попробуйте другой.", show_alert=True)
                return
            service = await get_service(session, service_id)
            # Сохраняем имя и телефон в профиль пользователя
            db_user = await get_or_create_user(session, telegram_id=user_tg.id, name=user_tg.full_name or user_tg.username)
            db_user.name = name
            db_user.phone = phone
            await session.flush()
            try:
                booking = await create_booking(
                    session,
                    user_id=db_user.id,
                    service_id=service_id,
                    booking_date=booking_date,
                    start_time=start_time,
                    end_time=end_time,
                    status=BookingStatus.confirmed,
                )
                await session.flush()
                booking_number = booking.id
            except Exception as exc:
                await session.rollback()
                await cb.answer("К сожалению, этот слот только что заняли. Попробуйте другой.", show_alert=True)
                await state.clear()
                return
    text = (
        f"<b>ВАША ЗАПИСЬ #{booking_number}</b>\n\n"
        f"Услуга: {service.title if service else service_id}\n"
        f"Дата: {_weekday_name(booking_date)}\n"
        f"Время: {start_time.strftime('%H:%M')}–{end_time.strftime('%H:%M')}\n"
        f"Продолжительность: {service.duration if service else '?'} мин.\n"
        f"Стоимость: {service.price if service else '?'}\n"
        f"Имя: {name}\n"
        f"Телефон: {phone}\n\n"
        "Если нужно отменить или изменить запись — напишите, пожалуйста, заранее."
    )
    await cb.message.edit_text(text, reply_markup=main_menu_kb())
    await cb.answer("Запись подтверждена ✨")
    await state.clear()
    # уведомление админу/мастеру
    try:
        from aiogram import Bot
        from bot.services import notifications
        bot = cb.bot
        # Get user from DB
        async with async_session() as usession:
            db_user = await get_or_create_user(usession, telegram_id=cb.from_user.id, name=cb.from_user.full_name or cb.from_user.username)
        await notifications.notify_master_new_booking(bot, booking, db_user, service)
        await notifications.notify_client_booking_created(bot, booking, db_user, service)
    except Exception as exc:
        logger.exception("Не удалось отправить уведомление: %s", exc)


@router.callback_query(F.data == "booking_edit")
async def edit_booking(cb: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(BookingStates.choosing_service)
    data = await state.get_data()
    service_id = data.get("service_id")
    async with async_session() as session:
        services = await list_active_services(session)
    kb = booking_services_kb(services)
    rows = kb.inline_keyboard + back_kb("main_menu").inline_keyboard
    await cb.message.edit_text(
        "Выбери новую услугу:", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows)
    )
    await cb.answer()


# ---- Отмена ----


@router.callback_query(F.data == "cancel_booking")
async def cancel_booking(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await cb.message.edit_text("Запись отменена. Если передумаешь — я всегда здесь ✨", reply_markup=main_menu_kb())
    await cb.answer()


# ---- Утилиты ----


def _valid_phone(phone: str) -> bool:
    return bool(re.fullmatch(r"\+7\d{10}", phone.replace(" ", "")))
