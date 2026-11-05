"""Бизнес-логика записи."""

from __future__ import annotations

import datetime
from typing import Sequence

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import Booking, BookingStatus, Break, Service, WorkingHour


# ---- Слоты ----


async def get_available_dates(
    session: AsyncSession,
    days: int = 14,
) -> list[datetime.date]:
    """Возвращает даты, на которые возможна запись."""
    today = datetime.date.today()
    end = today + datetime.timedelta(days=days)
    stmt = select(WorkingHour).where(
        and_(
            WorkingHour.is_working == True,  # noqa: E712
            WorkingHour.weekday == today.weekday(),
        )
    )
    # упрощённо: перебираем даты и проверяем рабочие часы
    result: list[datetime.date] = []
    for i in range(days):
        d = today + datetime.timedelta(days=i)
        # находим запись для weekday
        wstmt = select(WorkingHour).where(WorkingHour.weekday == d.weekday())
        wres = await session.execute(wstmt)
        wh = wres.scalar_one_or_none()
        if not wh or not wh.is_working:
            continue
        # проверяем, есть ли свободные слоты на этот день
        if await _has_free_slots(session, d, wh):
            result.append(d)
    return result


async def get_available_times(
    session: AsyncSession,
    date: datetime.date,
    service_duration: int,
    min_gap: int = 0,
) -> list[tuple[datetime.time, datetime.time]]:
    """Возвращает список свободных интервалов (start, end) на дату."""
    # проверяем, рабочий ли день
    wstmt = select(WorkingHour).where(WorkingHour.weekday == date.weekday())
    wres = await session.execute(wstmt)
    wh = wres.scalar_one_or_none()
    if not wh or not wh.is_working:
        return []

    # собираем занятые интервалы из confirmed/pending
    stmt = select(Booking).where(
        Booking.booking_date == date,
        Booking.status.in_([BookingStatus.pending, BookingStatus.confirmed]),
    )
    result = await session.execute(stmt)
    bookings = result.scalars().all()

    busy: list[tuple[datetime.time, datetime.time]] = [
        (b.start_time, b.end_time) for b in bookings
    ]

    # добавляем перерывы
    bstmt = select(Break).where(Break.weekday == date.weekday())
    bres = await session.execute(bstmt)
    breaks = bres.scalars().all()
    busy.extend((br.start_time, br.end_time) for br in breaks)

    # генерируем кандидатов из рабочего окна
    slots: list[tuple[datetime.time, datetime.time]] = []
    start_dt = datetime.datetime.combine(date, wh.start_time)
    end_dt = datetime.datetime.combine(date, wh.end_time)
    cursor = start_dt
    while cursor + datetime.timedelta(minutes=service_duration) <= end_dt:
        s = cursor.time()
        e = (cursor + datetime.timedelta(minutes=service_duration)).time()
        if not _overlaps_any(s, e, busy, min_gap):
            slots.append((s, e))
        cursor += datetime.timedelta(minutes=min_gap or 30)

    return slots


async def create_booking(
    session: AsyncSession,
    user_id: int,
    service_id: int,
    booking_date: datetime.date,
    start_time: datetime.time,
    end_time: datetime.time,
    name: str,
    phone: str,
    status: BookingStatus = BookingStatus.confirmed,
) -> Booking:
    """Создаёт запись с проверкой слота в одной транзакции."""
    if not await is_slot_free(session, booking_date, start_time, end_time):
        raise ValueError("Слот уже занят")

    booking = Booking(
        user_id=user_id,
        service_id=service_id,
        booking_date=booking_date,
        start_time=start_time,
        end_time=end_time,
        status=status,
    )
    session.add(booking)
    await session.flush()
    return booking


async def is_slot_free(
    session: AsyncSession,
    date: datetime.date,
    start: datetime.time,
    end: datetime.time,
    exclude_booking_id: int | None = None,
) -> bool:
    stmt = select(Booking).where(
        Booking.booking_date == date,
        Booking.status.in_([BookingStatus.pending, BookingStatus.confirmed]),
    )
    result = await session.execute(stmt)
    bookings = result.scalars().all()
    for b in bookings:
        if exclude_booking_id and b.id == exclude_booking_id:
            continue
        if not (end <= b.start_time or start >= b.end_time):
            return False
    return True


# ---- Вспомогательное ----


async def _has_free_slots(
    session: AsyncSession, date: datetime.date, working_hour: WorkingHour
) -> bool:
    """Быстрая проверка, есть ли хоть какие-то свободные слоты."""
    stmt = select(Booking).where(
        Booking.booking_date == date,
        Booking.status.in_([BookingStatus.pending, BookingStatus.confirmed]),
    )
    result = await session.execute(stmt)
    bookings = result.scalars().all()
    if not bookings:
        return True
    # если рабочий день больше самого длинного занятия — вероятно есть слоты
    # упрощённо: считаем, что если занятий < 12 и день 10-20 — есть
    return len(bookings) < 12


def _overlaps_any(
    start: datetime.time,
    end: datetime.time,
    busy: list[tuple[datetime.time, datetime.time]],
    min_gap: int = 0,
) -> bool:
    for b_start, b_end in busy:
        if _overlaps(start, end, b_start, b_end, min_gap):
            return True
    return False


def _overlaps(
    a_start: datetime.time,
    a_end: datetime.time,
    b_start: datetime.time,
    b_end: datetime.time,
    min_gap: int = 0,
) -> bool:
    # добавляем минимальный зазор
    a_end_gap = (
        datetime.datetime.combine(datetime.date.today(), a_end)
        + datetime.timedelta(minutes=min_gap)
    ).time()
    b_start_gap = (
        datetime.datetime.combine(datetime.date.today(), b_start)
        - datetime.timedelta(minutes=min_gap)
    ).time()
    return not (a_end_gap <= b_start or a_start >= b_end)
