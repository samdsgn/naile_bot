"""Админ: статистика."""

from __future__ import annotations

import datetime
import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import text

from bot.database.engine import async_session
from bot.database.models import BookingStatus
from bot.database.repository import (
    get_all_working_hours,
    get_service,
    list_all_bookings,
)
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import back_kb
from bot.styles import header

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_stats")
async def admin_stats(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    async with async_session() as session:
        all_bookings = await list_all_bookings(session)
        today = datetime.date.today()
        today_count = sum(1 for b in all_bookings if b.booking_date == today)
        next7 = [b for b in all_bookings if today <= b.booking_date <= today + datetime.timedelta(days=7)]
        clients_result = await session.execute(text("SELECT COUNT(*) FROM users"))
        clients_count = clients_result.scalar_one()
        cancelled = sum(1 for b in all_bookings if b.status == BookingStatus.cancelled)
        completed = sum(1 for b in all_bookings if b.status == BookingStatus.completed)
        no_show = sum(1 for b in all_bookings if b.status == BookingStatus.no_show)
        confirmed = sum(1 for b in all_bookings if b.status == BookingStatus.confirmed)
        revenue = 0
        for b in all_bookings:
            if b.status == BookingStatus.completed:
                service = await get_service(session, b.service_id) if b.service_id else None
                if service and service.price:
                    digits = "".join(ch for ch in service.price if ch.isdigit())
                    if digits:
                        revenue += int(digits)
        # Повторные клиенты
        user_visits: dict[int, int] = {}
        for b in all_bookings:
            if b.status == BookingStatus.completed:
                user_visits[b.user_id] = user_visits.get(b.user_id, 0) + 1
        repeat_clients = sum(1 for count in user_visits.values() if count > 1)
        # Заполняемость ближайших 7 дней
        working_hours = await get_all_working_hours(session)
        slots_total = 0
        slots_booked = 0
        for i in range(0, 7):
            d = today + datetime.timedelta(days=i)
            wh = next((w for w in working_hours if w.weekday == d.weekday() and w.is_working), None)
            if not wh:
                continue
            start_dt = datetime.datetime.combine(d, wh.start_time)
            end_dt = datetime.datetime.combine(d, wh.end_time)
            slots = 0
            cursor = start_dt
            while cursor + datetime.timedelta(minutes=30) <= end_dt:
                slots += 1
                cursor += datetime.timedelta(minutes=30)
            booked = sum(1 for b in all_bookings if b.booking_date == d and b.status in (BookingStatus.pending, BookingStatus.confirmed))
            slots_total += slots
            slots_booked += booked
        occupancy = f"{(slots_booked / slots_total * 100):.0f}%" if slots_total else "0%"
        # Прогноз выручки на 7 дней
        forecast = 0
        for b in next7:
            if b.status in (BookingStatus.pending, BookingStatus.confirmed):
                service = await get_service(session, b.service_id) if b.service_id else None
                if service and service.price:
                    digits = "".join(ch for ch in service.price if ch.isdigit())
                    if digits:
                        forecast += int(digits)
    text = (
        f"<b>Статистика</b>\n\n"
        f"Всего записей: {len(all_bookings)}\n"
        f"Записей сегодня: {today_count}\n"
        f"Записей на 7 дней: {len(next7)}\n"
        f"Клиентов: {clients_count}\n"
        f"Отмен: {cancelled}\n"
        f"Завершено: {completed}\n"
        f"Подтверждено: {confirmed}\n"
        f"Неявок: {no_show}\n"
        f"Выручка (примерно): {revenue} ₽\n"
        f"Прогноз на 7 дней: {forecast} ₽\n"
        f"Повторные клиенты: {repeat_clients}\n"
        f"Заполняемость 7д: {occupancy}"
    )
    await cb.message.edit_text(header("Статистика") + "\n\n" + text, reply_markup=back_kb("admin"))
    await cb.answer()
