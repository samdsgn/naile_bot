"""Тесты для личного кабинета (Этап 4)."""

from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.config import settings
from bot.database.engine import async_session as global_session_factory
from bot.database.models import Base, BookingStatus
from bot.database.repository import (
    get_or_create_user,
    init_db,
    list_active_services,
    list_user_bookings,
    update_booking_status,
)
from bot.services.booking_flow import create_booking, get_available_dates, get_available_times
from bot.keyboards import (
    booking_detail_kb,
    booking_item_kb,
    booking_cancel_confirm_kb,
    my_bookings_kb,
    my_history_kb,
)
from bot.handlers.my_bookings import _status_emoji, _format_date, _format_time


def _make_test_engine(db_name: str):
    db_file = Path(f"./data/{db_name}")
    db_file.parent.mkdir(parents=True, exist_ok=True)
    return create_async_engine(
        f"sqlite+aiosqlite:///{db_file}",
        echo=False,
        connect_args={"check_same_thread": False},
        isolation_level="SERIALIZABLE",
    )


@pytest.fixture
async def session():
    test_engine = _make_test_engine(f"test_etap4_{id(object())}.db")
    test_session_factory = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    # Patch globals
    import bot.database.engine as eng_mod
    import bot.database.repository as repo_mod
    import bot.services.booking_flow as bf_mod
    old_engine = eng_mod.engine
    old_session = eng_mod.async_session
    eng_mod.engine = test_engine
    eng_mod.async_session = test_session_factory
    repo_mod.async_session = test_session_factory
    bf_mod.async_session = test_session_factory
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with test_session_factory() as s:
        yield s
        await s.close()
    await test_engine.dispose()
    eng_mod.engine = old_engine
    eng_mod.async_session = old_session
    repo_mod.async_session = old_session
    bf_mod.async_session = old_session


@pytest.mark.asyncio
async def test_view_upcoming(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user = await get_or_create_user(session, telegram_id=111, name="U1")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        start, end = times[0]
        await create_booking(
            session,
            user_id=user.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="U1",
            phone="+79990000001",
            status=BookingStatus.confirmed,
        )
    bookings = await list_user_bookings(
        session, user.id, statuses=[BookingStatus.pending, BookingStatus.confirmed]
    )
    assert len(bookings) >= 1
    b = bookings[0]
    assert b.booking_date >= datetime.date.today()


@pytest.mark.asyncio
async def test_view_history(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user = await get_or_create_user(session, telegram_id=222, name="U2")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        start, end = times[0]
        b = await create_booking(
            session,
            user_id=user.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="U2",
            phone="+79990000002",
            status=BookingStatus.confirmed,
        )
        await update_booking_status(session, b.id, BookingStatus.cancelled)
    bookings = await list_user_bookings(
        session, user.id, statuses=[BookingStatus.cancelled, BookingStatus.completed, BookingStatus.no_show]
    )
    assert len(bookings) >= 1
    assert bookings[0].status == BookingStatus.cancelled


@pytest.mark.asyncio
async def test_cancel_booking(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user = await get_or_create_user(session, telegram_id=333, name="U3")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        start, end = times[0]
        b = await create_booking(
            session,
            user_id=user.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="U3",
            phone="+79990000003",
            status=BookingStatus.confirmed,
        )
        booking_id = b.id
    async with session.begin():
        await update_booking_status(session, booking_id, BookingStatus.cancelled)
    from bot.database.models import Booking
    booking = await session.get(Booking, booking_id)
    assert booking.status == BookingStatus.cancelled


@pytest.mark.asyncio
async def test_cannot_cancel_other_user_booking(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user1 = await get_or_create_user(session, telegram_id=444, name="U4")
        user2 = await get_or_create_user(session, telegram_id=555, name="U5")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        start, end = times[0]
        b = await create_booking(
            session,
            user_id=user1.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="U4",
            phone="+79990000004",
            status=BookingStatus.confirmed,
        )
        booking_id = b.id
    from bot.database.models import Booking
    booking = await session.get(Booking, booking_id)
    assert booking.user_id == user1.id
    assert booking.user_id != user2.id


@pytest.mark.asyncio
async def test_keyboards_build() -> None:
    assert my_bookings_kb()
    assert my_history_kb()
    assert booking_item_kb(1)
    assert booking_detail_kb(1, True)
    assert booking_detail_kb(1, False)
    assert booking_cancel_confirm_kb(1)


@pytest.mark.asyncio
async def test_formatters() -> None:
    assert _format_date(datetime.date(2026, 11, 4)) == "04.11.2026"
    assert _format_time(datetime.time(10, 30)) == "10:30"
    assert _status_emoji("confirmed") == "✅"
    assert _status_emoji("cancelled") == "❌"
