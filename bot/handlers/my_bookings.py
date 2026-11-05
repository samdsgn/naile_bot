"""Мои записи — личный кабинет."""

from __future__ import annotations

import datetime
import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from bot.database.engine import async_session
from bot.database.models import BookingStatus, Service
from bot.database.repository import (
    get_booking,
    list_active_services,
    list_user_bookings,
    update_booking_status,
)
from bot.keyboards import (
    booking_cancel_confirm_kb,
    booking_dates_kb,
    booking_detail_kb,
    booking_item_kb,
    my_bookings_kb,
    my_history_kb,
)
from bot.services.booking_flow import get_available_dates, is_slot_free
from bot.states.booking import BookingStates

logger = logging.getLogger("naile")
router = Router()


async def _get_user(cb: CallbackQuery):
    from bot.database.repository import get_or_create_user
    from bot.database.engine import async_session
    async with async_session() as session:
        return await get_or_create_user(session, telegram_id=cb.from_user.id, name=cb.from_user.full_name or cb.from_user.username)


def _status_emoji(status: str) -> str:
    return {
        "pending": "⏳",
        "confirmed": "✅",
        "cancelled": "❌",
        "completed": "🏁",
        "no_show": "🙈",
    }.get(status, "❓")


def _format_date(d: datetime.date) -> str:
    return d.strftime("%d.%m.%Y")


def _format_time(t: datetime.time) -> str:
    return t.strftime("%H:%M")


from bot.styles import booking_summary, empty_state, header, status_badge


async def _show_upcoming(cb: CallbackQuery, user) -> None:
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    from bot.keyboards import main_menu_kb
    async with async_session() as session:
        bookings = await list_user_bookings(
            session,
            user.id,
            statuses=[BookingStatus.pending, BookingStatus.confirmed],
        )
        # Eagerly load service titles
        for b in bookings:
            if b.service_id:
                svc = await session.get(Service, b.service_id)
                b._svc_title = svc.title if svc else "Услуга"
            else:
                b._svc_title = "Услуга"
    today = datetime.date.today()
    upcoming = [
        b for b in bookings if b.booking_date >= today and b.status in (BookingStatus.pending, BookingStatus.confirmed)
    ]
    upcoming.sort(key=lambda b: (b.booking_date, b.start_time))
    if not upcoming:
        text = empty_state("У тебя пока нет предстоящих записей ✨")
        kb = main_menu_kb()
    else:
        lines = [header("Мои записи") + "\n"]
        for b in upcoming:
            emoji = "✅" if b.status.value == "confirmed" else "⏳"
            svc = b._svc_title if hasattr(b, "_svc_title") else "Услуга"
            lines.append(f"{emoji} {svc} — {b.booking_date.strftime('%d.%m')} {b.start_time.strftime('%H:%M')}–{b.end_time.strftime('%H:%M')}")
        text = "\n".join(lines)
        kb_rows = []
        for b in upcoming:
            svc = b._svc_title if hasattr(b, "_svc_title") else "Услуга"
            kb_rows.append([InlineKeyboardButton(text=f"{svc} {b.booking_date.strftime('%d.%m')} {b.start_time.strftime('%H:%M')}", callback_data=f"mybooking_view_{b.id}")])
        kb_rows.append([InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")])
        kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer(text, reply_markup=kb)
    await cb.answer()

# ---- Вкладки ----


@router.callback_query(F.data == "mybookings")
async def my_bookings_tabs(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    await _show_upcoming(cb, user)


# ---- Предстоящие ----


@router.callback_query(F.data == "mybooking_upcoming")
async def my_bookings_upcoming(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    await _show_upcoming(cb, user)


@router.callback_query(F.data.startswith("mybooking_reschedule_"))
async def my_booking_reschedule(cb: CallbackQuery, state: FSMContext) -> None:
    user = await _get_user(cb)
    booking_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking or booking.user_id != user.id:
            await cb.answer("Запись не найдена", show_alert=True)
            return
        if booking.status not in (BookingStatus.pending, BookingStatus.confirmed):
            await cb.answer("Эту запись уже нельзя перенести", show_alert=True)
            return
        if booking.booking_date < datetime.date.today():
            await cb.answer("Нельзя перенести запись на сегодня или в прошлом", show_alert=True)
            return
        # Cancel the booking
        booking.status = BookingStatus.cancelled
        await session.commit()
        service_id = booking.service_id
        user_name = user.name
        user_phone = user.phone
        # Start new booking with same service, go directly to date selection
        await state.clear()
        await state.set_state(BookingStates.choosing_date)
        await state.update_data(service_id=service_id, date=None, start_time=None, end_time=None, name=user_name, phone=user_phone)
        async with async_session() as session:
            dates = await get_available_dates(session)
        from bot.handlers.booking import _weekday_name
        await cb.message.answer("Выбери новую дату:", reply_markup=booking_dates_kb([(_weekday_name(d), d.isoformat()) for d in dates]))
        await cb.answer()


@router.callback_query(F.data == "mybooking_history")
async def my_bookings_history(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    async with async_session() as session:
        bookings = await list_user_bookings(
            session,
            user.id,
            statuses=[BookingStatus.cancelled, BookingStatus.completed, BookingStatus.no_show],
        )
    bookings.sort(key=lambda b: (b.booking_date, b.start_time), reverse=True)
    if not bookings:
        text = empty_state("История записей пуста")
        kb = my_bookings_kb()
    else:
        lines = [header("История записей") + "\n"]
        for b in bookings[:20]:
            emoji = _status_emoji(b.status.value)
            lines.append(
                f"{emoji} #{b.id} {_format_date(b.booking_date)} "
                f"{_format_time(b.start_time)}–{_format_time(b.end_time)} [{b.status.value}]"
            )
        text = "\n".join(lines)
        kb = my_bookings_kb()
    await cb.message.edit_text(text, reply_markup=kb)
    await cb.answer()


# ---- Детали записи ----


@router.callback_query(F.data.startswith("mybooking_view_"))
async def my_booking_detail(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    booking_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking or booking.user_id != user.id:
            await cb.answer("Запись не найдена или не принадлежит тебе", show_alert=True)
            return
        from bot.database.models import Service
        service = await session.get(Service, booking.service_id) if booking.service_id else None
    text = (
        header("NAILÉ STUDIO")
        + "\n\n"
        + f"Номер записи: #{booking.id}\n\n"
        + f"Услуга: {service.title if service else '—'}\n"
        + f"Дата: {_format_date(booking.booking_date)}\n"
        + f"Время: {_format_time(booking.start_time)}–{_format_time(booking.end_time)}\n"
        + f"Стоимость: {service.price if service else '—'}\n"
        + f"Статус: {status_badge(booking.status)}"
    )
    can_cancel = booking.status in (BookingStatus.pending, BookingStatus.confirmed) and booking.booking_date >= datetime.date.today()
    kb = booking_detail_kb(booking.id, can_cancel)
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer(text, reply_markup=kb)
    await cb.answer()


# ---- Отмена записи ----


@router.callback_query(F.data.regexp(r"^mybooking_cancel_\d+$"))
async def my_booking_cancel_confirm(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    booking_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking or booking.user_id != user.id:
            await cb.answer("Запись не найдена", show_alert=True)
            return
        if booking.status not in (BookingStatus.pending, BookingStatus.confirmed):
            await cb.answer("Эту запись уже нельзя отменить", show_alert=True)
            return
        if booking.booking_date < datetime.date.today():
            await cb.answer("Нельзя отменить запись на сегодня или в прошлом", show_alert=True)
            return
    await cb.message.edit_text(
        "Ты уверена, что хочешь отменить запись? Это действие нельзя будет отменить.",
        reply_markup=booking_cancel_confirm_kb(booking_id),
    )
    await cb.answer()


@router.callback_query(F.data.startswith("mybooking_cancel_do_"))
async def my_booking_cancel_do(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    booking_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking or booking.user_id != user.id:
            await cb.answer("Запись не найдена", show_alert=True)
            return
        if booking.status not in (BookingStatus.pending, BookingStatus.confirmed):
            await cb.answer("Запись уже отменена или завершена", show_alert=True)
            return
        if booking.booking_date < datetime.date.today():
            await cb.answer("Нельзя отменить запись на сегодня или в прошлом", show_alert=True)
            return
        # Проверяем слот ещё раз (он освободится)
        was_free = await is_slot_free(
            session,
            booking.booking_date,
            booking.start_time,
            booking.end_time,
            exclude_booking_id=booking.id,
        )
        # Отменяем
        booking.status = BookingStatus.cancelled
        await session.commit()
        from bot.database.models import Service
        service = await session.get(Service, booking.service_id) if booking.service_id else None
    text = "Запись отменена ✨\n\nЕсли передумаешь — напиши, пожалуйста, заранее."
    try:
        await cb.message.edit_text(text, reply_markup=my_bookings_kb())
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer(text, reply_markup=my_bookings_kb())
    await cb.answer()
    # Уведомление админу/мастеру
    try:
        from aiogram import Bot
        from bot.services import notifications
        bot = cb.bot
        await notifications.notify_master_booking_cancelled(bot, booking, user, service)
        await notifications.notify_client_booking_cancelled(bot, booking, user, service)
    except Exception as exc:
        logger.exception("Не удалось отправить уведомление об отмене: %s", exc)


# ---- Возврат ----


@router.callback_query(F.data == "mybookings_back")
async def my_bookings_back(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    await _show_upcoming(cb, user)
