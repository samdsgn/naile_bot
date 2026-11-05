"""Тесты для системы записи (Этап 3)."""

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
from bot.database.models import Base, BookingStatus, Service
from bot.database.repository import (
    get_or_create_user,
    init_db,
    list_active_services,
)
from bot.services.booking_flow import (
    create_booking,
    get_available_dates,
    get_available_times,
    is_slot_free,
)
from bot.keyboards import (
    booking_services_kb,
    booking_dates_kb,
    booking_times_kb,
    booking_confirm_kb,
    booking_phone_kb,
    booking_back_kb,
)
from bot.states.booking import BookingStates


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
    test_engine = _make_test_engine(f"test_etap3_{id(object())}.db")
    test_session_factory = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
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
async def test_successful_booking(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user = await get_or_create_user(session, telegram_id=111222, name="Тест")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        assert dates, "Нет доступных дат"
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        assert times, "Нет доступных слотов"
        start, end = times[0]
        booking = await create_booking(
            session,
            user_id=user.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="Тест",
            phone="+79991234567",
            status=BookingStatus.confirmed,
        )
        assert booking.id is not None
        assert booking.status == BookingStatus.confirmed


@pytest.mark.asyncio
async def test_parallel_booking_denied(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user1 = await get_or_create_user(session, telegram_id=333444, name="User1")
        user2 = await get_or_create_user(session, telegram_id=555666, name="User2")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        assert times, "Нет доступных слотов"
        start, end = times[0]
        b1 = await create_booking(
            session,
            user_id=user1.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="User1",
            phone="+79990000001",
        )
        first_start, first_end = b1.start_time, b1.end_time
    async with session.begin():
        with pytest.raises(ValueError):
            await create_booking(
                session,
                user_id=user2.id,
                service_id=service.id,
                booking_date=booking_date,
                start_time=first_start,
                end_time=first_end,
                name="User2",
                phone="+79990000002",
            )


@pytest.mark.asyncio
async def test_long_service_overlap(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user = await get_or_create_user(session, telegram_id=777888, name="Long")
        service = (await list_active_services(session))[0]
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        start, end = times[0]
        b1 = await create_booking(
            session,
            user_id=user.id,
            service_id=service.id,
            booking_date=booking_date,
            start_time=start,
            end_time=end,
            name="Long",
            phone="+79990000003",
        )
    candidate_start = (
        datetime.datetime.combine(datetime.date.today(), start)
        + datetime.timedelta(minutes=30)
    ).time()
    candidate_end = (
        datetime.datetime.combine(datetime.date.today(), candidate_start)
        + datetime.timedelta(minutes=service.duration)
    ).time()
    free = await is_slot_free(session, booking_date, candidate_start, candidate_end)
    assert free is False


@pytest.mark.asyncio
async def test_no_booking_on_day_off(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    dates = await get_available_dates(session, days=14)
    assert all(d.weekday() != 6 for d in dates), "Выходной попал в доступные даты"


@pytest.mark.asyncio
async def test_keyboards_build() -> None:
    services = [Service(id=1, title="У", price="100", duration=60, is_active=True)]
    assert booking_services_kb(services)
    assert booking_dates_kb([("сегодня", "2026-11-04")])
    assert booking_times_kb([("10:00-11:00", "10:00:00|11:00:00")])
    assert booking_confirm_kb()
    assert booking_phone_kb()
    assert booking_back_kb()

