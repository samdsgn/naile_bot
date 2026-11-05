"""Тесты для административной панели (Этап 5)."""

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
    list_all_bookings,
    list_gallery_all,
    list_user_bookings,
    set_setting,
    update_booking_status,
    create_service,
    update_service,
    toggle_gallery_item,
    remove_gallery_item,
    save_working_hour,
)
from bot.handlers.admin import _is_admin
from bot.keyboards import (
    admin_kb,
    admin_services_kb,
    admin_bookings_kb,
    admin_booking_detail_kb,
    admin_clients_kb,
    admin_schedule_kb,
    admin_settings_kb,
    admin_gallery_kb,
    admin_confirm_kb,
    admin_schedule_day_kb,
)
from bot.states.admin import AdminServiceStates, AdminGalleryStates, AdminScheduleStates, AdminSettingsStates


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
    test_engine = _make_test_engine(f"test_etap5_{id(object())}.db")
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
async def test_admin_access(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    admin = await get_or_create_user(session, telegram_id=999, name="Admin")
    admin.is_admin = True
    await session.commit()
    assert _is_admin(admin) is True


@pytest.mark.asyncio
async def test_non_admin_access(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    user = await get_or_create_user(session, telegram_id=888, name="User")
    assert _is_admin(user) is False


@pytest.mark.asyncio
async def test_service_crud(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    svc = await create_service(session, title="Test", description="d", price="100", duration=60)
    assert svc.id is not None
    updated = await update_service(session, svc.id, title="Test2", price="200")
    assert updated.title == "Test2"
    assert updated.price == "200"


@pytest.mark.asyncio
async def test_booking_status_change(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    async with session.begin():
        user = await get_or_create_user(session, telegram_id=111, name="U")
        service = (await list_active_services(session))[0]
        from bot.services.booking_flow import get_available_dates, get_available_times, create_booking
        dates = await get_available_dates(session)
        booking_date = dates[0]
        times = await get_available_times(session, booking_date, service.duration)
        start, end = times[0]
        b = await create_booking(session, user_id=user.id, service_id=service.id, booking_date=booking_date, start_time=start, end_time=end, name="U", phone="+79990000001")
        booking_id = b.id
    await update_booking_status(session, booking_id, BookingStatus.cancelled)
    from bot.database.models import Booking
    booking = await session.get(Booking, booking_id)
    assert booking.status == BookingStatus.cancelled


@pytest.mark.asyncio
async def test_gallery_toggle_delete(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    item = await remove_gallery_item(session, 999)
    assert item is False


@pytest.mark.asyncio
async def test_schedule_save(session: AsyncSession) -> None:
    await init_db(session)
    await session.commit()
    await save_working_hour(session, 0, datetime.time(9, 0), datetime.time(18, 0), is_working=True)
    from bot.database.repository import get_working_hours
    wh = await get_working_hours(session, 0)
    assert wh.start_time == datetime.time(9, 0)
    assert wh.end_time == datetime.time(18, 0)


@pytest.mark.asyncio
async def test_keyboards_build() -> None:
    assert admin_kb()
    assert admin_bookings_kb()
    assert admin_clients_kb()
    assert admin_schedule_kb()
    assert admin_settings_kb()
    assert admin_schedule_day_kb(0, True)
    assert admin_schedule_day_kb(6, False)
