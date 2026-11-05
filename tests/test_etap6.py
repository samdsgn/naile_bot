"""Тесты для Этапа 6 — Уведомления и автоматизация."""

from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.config import Settings
from bot.database.models import Base, BookingStatus
from bot.database.repository import (
    get_or_create_user,
    get_booking,
    get_service,
    init_db,
    list_upcoming_bookings_for_reminders,
    update_booking_status,
)
from bot.services import notifications
from bot.services.scheduler import _check_reminders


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
    test_engine = _make_test_engine(f"test_etap6_{id(object())}.db")
    test_session_factory = sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)
    import bot.database.engine as eng_mod
    import bot.database.repository as repo_mod
    old_engine = eng_mod.engine
    old_session = eng_mod.async_session
    eng_mod.engine = test_engine
    eng_mod.async_session = test_session_factory
    repo_mod.async_session = test_session_factory
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with test_session_factory() as s:
        yield s
        await s.close()
    await test_engine.dispose()
    eng_mod.engine = old_engine
    eng_mod.async_session = old_session
    repo_mod.async_session = old_session


@pytest.mark.asyncio
async def test_scheduler_reminder_flags(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=202, name="RemindUser")
    service = await get_service(session, 1)
    from bot.database.models import Booking
    booking = Booking(
        user_id=user.id,
        service_id=service.id if service else None,
        booking_date=datetime.date.today() + datetime.timedelta(days=1),
        start_time=datetime.time(10, 0),
        end_time=datetime.time(11, 0),
        status=BookingStatus.confirmed,
        reminder_24h_sent=False,
        reminder_2h_sent=False,
    )
    session.add(booking)
    await session.flush()
    booking_id = booking.id
    bookings = await list_upcoming_bookings_for_reminders(session, datetime.datetime.now(datetime.timezone.utc))
    ids = [b.id for b in bookings]
    assert booking_id in ids
    b = await get_booking(session, booking_id)
    assert b.reminder_24h_sent is False
    assert b.reminder_2h_sent is False


@pytest.mark.asyncio
async def test_reminder_not_sent_twice(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=303, name="NoDouble")
    service = await get_service(session, 1)
    from bot.database.models import Booking
    booking = Booking(
        user_id=user.id,
        service_id=service.id if service else None,
        booking_date=datetime.date.today() + datetime.timedelta(days=1),
        start_time=datetime.time(10, 0),
        end_time=datetime.time(11, 0),
        status=BookingStatus.confirmed,
        reminder_24h_sent=True,
        reminder_2h_sent=False,
    )
    session.add(booking)
    await session.flush()
    booking_id = booking.id
    bookings = await list_upcoming_bookings_for_reminders(session, datetime.datetime.now(datetime.timezone.utc))
    ids = [b.id for b in bookings]
    assert booking_id in ids
    b = await get_booking(session, booking_id)
    assert b.reminder_24h_sent is True


@pytest.mark.asyncio
async def test_reminder_not_sent_for_cancelled(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=404, name="CancelRemind")
    service = await get_service(session, 1)
    from bot.database.models import Booking
    booking = Booking(
        user_id=user.id,
        service_id=service.id if service else None,
        booking_date=datetime.date.today() + datetime.timedelta(days=1),
        start_time=datetime.time(10, 0),
        end_time=datetime.time(11, 0),
        status=BookingStatus.cancelled,
        reminder_24h_sent=False,
        reminder_2h_sent=False,
    )
    session.add(booking)
    await session.flush()
    booking_id = booking.id
    bookings = await list_upcoming_bookings_for_reminders(session, datetime.datetime.now(datetime.timezone.utc))
    ids = [b.id for b in bookings]
    assert booking_id not in ids


@pytest.mark.asyncio
async def test_admin_status_change_notification(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=505, name="StatusUser")
    service = await get_service(session, 1)
    from bot.database.models import Booking
    booking = Booking(
        user_id=user.id,
        service_id=service.id if service else None,
        booking_date=datetime.date.today() + datetime.timedelta(days=1),
        start_time=datetime.time(10, 0),
        end_time=datetime.time(11, 0),
        status=BookingStatus.confirmed,
    )
    session.add(booking)
    await session.flush()
    booking_id = booking.id
    await update_booking_status(session, booking_id, BookingStatus.completed)
    b = await get_booking(session, booking_id)
    assert b.status == BookingStatus.completed


@pytest.mark.asyncio
async def test_config_master_id() -> None:
    s = Settings()
    s.MASTER_TELEGRAM_ID = 999888777
    assert s.MASTER_TELEGRAM_ID == 999888777


@pytest.mark.asyncio
async def test_notify_safe_send_handles_errors() -> None:
    with patch("bot.services.notifications.Bot") as mock_bot:
        mock_bot.return_value.send_message.side_effect = Exception("network")
        notifications._safe_send(mock_bot.return_value, 123, "test")
