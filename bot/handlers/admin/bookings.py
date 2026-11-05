"""Админ: записи."""

from __future__ import annotations

import datetime
import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from sqlalchemy import text

from bot.database.engine import async_session
from bot.database.models import BookingStatus, Service, User
from bot.database.repository import (
    get_booking,
    get_service,
    list_all_bookings,
    update_booking_status,
)
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import admin_bookings_kb, admin_booking_detail_kb, admin_confirm_kb, admin_kb
from bot.services import notifications
from bot.styles import empty_state, header, status_badge

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_bookings")
async def admin_bookings(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    today = datetime.date.today()
    async with async_session() as session:
        bookings = await list_all_bookings(session)
    upcoming = [b for b in bookings if b.booking_date >= today]
    upcoming.sort(key=lambda b: (b.booking_date, b.start_time))
    if not upcoming:
        text = empty_state("Пока нет предстоящих записей")
        await cb.message.edit_text(text, reply_markup=admin_bookings_kb())
    else:
        lines = [header("Записи") + "\n"]
        for b in upcoming[:20]:
            lines.append(f"#{b.id} {b.booking_date.isoformat()} {b.start_time.strftime('%H:%M')} [{status_badge(b.status)}]")
        text = "\n".join(lines)
        await cb.message.edit_text(text, reply_markup=admin_bookings_kb())
    await cb.answer()


@admin_router.callback_query(F.data.startswith("admin_booking_"))
async def admin_booking_detail(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    booking_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking:
            await cb.answer("Запись не найдена", show_alert=True)
            return
        user_obj = await session.get(User, booking.user_id)
        service = await get_service(session, booking.service_id) if booking.service_id else None
    text = (
        header("Запись #" + str(booking.id))
        + "\n\n"
        + f"Клиент: {user_obj.name if user_obj else '—'}\n"
        + f"Услуга: {service.title if service else '—'}\n"
        + f"Дата: {booking.booking_date.isoformat()}\n"
        + f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n"
        + f"Статус: {status_badge(booking.status)}"
    )
    await cb.message.edit_text(text, reply_markup=admin_booking_detail_kb(booking.id, booking.status))
    await cb.answer()


@admin_router.callback_query(F.data.startswith("admin_booking_set_status_"))
async def admin_booking_set_status(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    parts = cb.data.split("_")
    booking_id = int(parts[-2])
    new_status = BookingStatus(parts[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking:
            await cb.answer("Запись не найдена", show_alert=True)
            return
        client = await session.get(User, booking.user_id)
        service = await session.get(Service, booking.service_id) if booking.service_id else None
        booking.status = new_status
        await session.commit()
    await cb.answer(f"Статус обновлён на {new_status.value}")
    try:
        from aiogram import Bot
        bot = cb.bot
        await notifications.notify_master_booking_status_changed(bot, booking, client, service, new_status)
    except Exception as exc:
        logger.exception("Не удалось отправить уведомление о смене статуса: %s", exc)
    await admin_booking_detail(cb, user)


@admin_router.callback_query(F.data.startswith("admin_booking_cancel_"))
async def admin_booking_cancel(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    booking_id = int(cb.data.split("_")[-1])
    await cb.message.edit_text(
        "Отменить эту запись? Клиенту будет отправлено уведомление.",
        reply_markup=admin_confirm_kb("cancel", booking_id),
    )
    await cb.answer()


@admin_router.callback_query(F.data.startswith("admin_confirm_cancel_"))
async def admin_confirm_cancel(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    booking_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        booking = await get_booking(session, booking_id)
        if not booking:
            await cb.answer("Запись не найдена", show_alert=True)
            return
        booking.status = BookingStatus.cancelled
        await session.commit()
        client = await session.get(User, booking.user_id)
        service = await session.get(Service, booking.service_id) if booking.service_id else None
    # уведомление клиенту
    try:
        from aiogram import Bot
        bot = cb.bot
        await notifications.notify_master_booking_cancelled(bot, booking, client, service)
        await notifications.notify_client_booking_cancelled(bot, booking, client, service)
    except Exception as exc:
        logger.exception("Не удалось уведомить клиента об отмене: %s", exc)
    await cb.answer("Запись отменена")
    await admin_booking_detail(cb, user)
