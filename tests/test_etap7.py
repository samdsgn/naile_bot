"""Финальные интеграционные тесты (Этап 7)."""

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
    list_active_services,
    list_all_bookings,
    list_gallery_all,
    list_user_bookings,
    save_break,
    save_working_hour,
    set_setting,
    toggle_gallery_item,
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
    test_engine = _make_test_engine(f"test_etap7_{id(object())}.db")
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
async def test_booking_creation_and_double_booking_blocked(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=1001, name="FinalUser")
    service = (await list_active_services(session))[0]
    from bot.services.booking_flow import get_available_dates, get_available_times, create_booking
    dates = await get_available_dates(session)
    booking_date = dates[0]
    times = await get_available_times(session, booking_date, service.duration)
    start, end = times[0]
    b1 = await create_booking(session, user_id=user.id, service_id=service.id, booking_date=booking_date, start_time=start, end_time=end, name="Final", phone="+79990000001")
    assert b1.id is not None
    with pytest.raises(ValueError):
        await create_booking(session, user_id=user.id, service_id=service.id, booking_date=booking_date, start_time=start, end_time=end, name="Final2", phone="+79990000002")


@pytest.mark.asyncio
async def test_cancel_booking_and_notify(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=1002, name="CancelUser")
    service = (await list_active_services(session))[0]
    from bot.services.booking_flow import get_available_dates, get_available_times, create_booking
    dates = await get_available_dates(session)
    booking_date = dates[0]
    times = await get_available_times(session, booking_date, service.duration)
    start, end = times[0]
    booking = await create_booking(session, user_id=user.id, service_id=service.id, booking_date=booking_date, start_time=start, end_time=end, name="Cancel", phone="+79990000003")
    await update_booking_status(session, booking.id, BookingStatus.cancelled)
    b = await get_booking(session, booking.id)
    assert b.status == BookingStatus.cancelled
    with patch("bot.services.notifications._safe_send") as mock_send:
        from bot.services import notifications
        await notifications.notify_client_booking_cancelled(None, b, user, service)
        assert mock_send.called is True


@pytest.mark.asyncio
async def test_admin_access_and_client_isolation(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    admin = await get_or_create_user(session, telegram_id=2001, name="Admin")
    admin.is_admin = True
    await session.commit()
    user = await get_or_create_user(session, telegram_id=1003, name="Other")
    service = (await list_active_services(session))[0]
    from bot.services.booking_flow import get_available_dates, get_available_times, create_booking
    dates = await get_available_dates(session)
    booking_date = dates[0]
    times = await get_available_times(session, booking_date, service.duration)
    start, end = times[0]
    booking = await create_booking(session, user_id=user.id, service_id=service.id, booking_date=booking_date, start_time=start, end_time=end, name="Other", phone="+79990000004")
    from bot.handlers.admin import _is_admin
    assert _is_admin(admin) is True
    assert _is_admin(user) is False
    all_bookings = await list_all_bookings(session)
    assert booking.id in [b.id for b in all_bookings]
    user_bookings = await list_user_bookings(session, user.id)
    assert booking.id in [b.id for b in user_bookings]


@pytest.mark.asyncio
async def test_schedule_change_persists(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    await save_working_hour(session, 0, datetime.time(9, 0), datetime.time(18, 0), is_working=True)
    await save_break(session, 0, datetime.time(13, 0), datetime.time(14, 0))
    from bot.database.repository import get_working_hours, get_breaks
    wh = await get_working_hours(session, 0)
    assert wh.start_time == datetime.time(9, 0)
    assert wh.end_time == datetime.time(18, 0)
    brks = await get_breaks(session, 0)
    assert any(b.start_time == datetime.time(13, 0) for b in brks)


@pytest.mark.asyncio
async def test_settings_and_gallery_persistence(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    await set_setting(session, "studio_name", "NAILÉ DEMO")
    from bot.database.repository import get_setting
    val = await get_setting(session, "studio_name")
    assert val == "NAILÉ DEMO"
    item = await toggle_gallery_item(session, 999)
    assert item is None
    gallery = await list_gallery_all(session)
    assert isinstance(gallery, list)


@pytest.mark.asyncio
async def test_config_requires_token_and_admin() -> None:
    s = Settings()
    assert s.validate() != []
