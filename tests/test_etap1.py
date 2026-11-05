"""Тесты для базовой инициализации БД и репозиториев."""

from __future__ import annotations

import datetime
import os
import sys
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

# Используем отдельную тестовую БД
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./data/test_naile.db")

# Убедимся, что проект виден
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.config import settings
from bot.database.engine import async_session, engine
from bot.database.models import Base, BookingStatus
from bot.database.repository import (
    get_or_create_user,
    list_active_services,
    list_date_bookings,
    list_gallery,
    is_slot_free,
    get_setting,
    init_db,
    get_working_hours,
)


@pytest.fixture(scope="module")
async def db() -> AsyncSession:
    # Пересоздаём таблицы для теста
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with async_session() as session:
        await init_db(session)
        await session.commit()
        yield session
        await session.close()
    # Удаляем тестовую БД
    test_db = Path("./data/test_naile.db")
    if test_db.exists():
        test_db.unlink()


@pytest.mark.asyncio
async def test_user_creation(db: AsyncSession) -> None:
    user = await get_or_create_user(db, telegram_id=999888, name="Тестовый")
    assert user.telegram_id == 999888
    assert user.name == "Тестовый"


@pytest.mark.asyncio
async def test_demo_services_exist(db: AsyncSession) -> None:
    services = await list_active_services(db)
    assert len(services) >= 6, f"Ожидалось >=6 услуг, найдено {len(services)}"
    titles = [s.title for s in services]
    assert "Маникюр без покрытия" in titles


@pytest.mark.asyncio
async def test_working_hours(db: AsyncSession) -> None:
    wh = await get_working_hours(db, 0)  # пн
    assert wh is not None
    assert wh.is_working is True


@pytest.mark.asyncio
async def test_booking_slot_conflict(db: AsyncSession) -> None:
    from bot.database.repository import create_booking

    b = await create_booking(
        db,
        user_id=1,
        service_id=1,
        booking_date=datetime.date(2099, 1, 1),
        start_time=datetime.time(10, 0),
        end_time=datetime.time(11, 0),
        status=BookingStatus.confirmed,
    )
    free = await is_slot_free(
        db,
        date=datetime.date(2099, 1, 1),
        start=datetime.time(10, 30),
        end=datetime.time(11, 30),
    )
    assert free is False

    free2 = await is_slot_free(
        db,
        date=datetime.date(2099, 1, 2),
        start=datetime.time(10, 0),
        end=datetime.time(11, 0),
    )
    assert free2 is True
