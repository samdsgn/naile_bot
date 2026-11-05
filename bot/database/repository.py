"""Репозитории для работы с БД."""

from __future__ import annotations

import datetime
from typing import Sequence

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.engine import engine
from bot.database.models import (
    Base,
    Booking,
    BookingStatus,
    Break,
    GalleryItem,
    Service,
    Setting,
    User,
    WorkingHour,
)


# ---- User ----

async def get_or_create_user(
    session: AsyncSession, telegram_id: int, name: str | None = None
) -> User:
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if user is None:
        user = User(telegram_id=telegram_id, name=name)
        session.add(user)
        await session.flush()
    return user


async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> User | None:
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_admin_ids(session: AsyncSession) -> list[int]:
    stmt = select(User.telegram_id).where(User.is_admin == True)  # noqa: E712
    result = await session.execute(stmt)
    return [row[0] for row in result.fetchall()]


# ---- Service ----

async def list_active_services(session: AsyncSession) -> Sequence[Service]:
    stmt = select(Service).where(Service.is_active == True).order_by(Service.id)  # noqa: E712
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_service(session: AsyncSession, service_id: int) -> Service | None:
    return await session.get(Service, service_id)


# ---- Booking ----

async def create_booking(
    session: AsyncSession,
    user_id: int,
    service_id: int | None,
    booking_date: datetime.date,
    start_time: datetime.time,
    end_time: datetime.time,
    status: BookingStatus = BookingStatus.pending,
) -> Booking:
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


async def list_user_bookings(
    session: AsyncSession, user_id: int, statuses: list[BookingStatus] | None = None
) -> Sequence[Booking]:
    stmt = select(Booking).where(Booking.user_id == user_id).order_by(Booking.booking_date.desc())
    if statuses:
        stmt = stmt.where(Booking.status.in_(statuses))
    result = await session.execute(stmt)
    return result.scalars().all()


async def list_date_bookings(
    session: AsyncSession, date: datetime.date, statuses: list[BookingStatus] | None = None
) -> Sequence[Booking]:
    stmt = (
        select(Booking)
        .where(Booking.booking_date == date)
        .order_by(Booking.start_time)
    )
    if statuses:
        stmt = stmt.where(Booking.status.in_(statuses))
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_booking(session: AsyncSession, booking_id: int) -> Booking | None:
    return await session.get(Booking, booking_id)


async def get_booking_with_details(session: AsyncSession, booking_id: int) -> tuple[Booking, User | None, Service | None] | None:
    booking = await session.get(Booking, booking_id)
    if not booking:
        return None
    user = await session.get(User, booking.user_id)
    service = await session.get(Service, booking.service_id) if booking.service_id else None
    return booking, user, service


async def update_booking_status(
    session: AsyncSession, booking_id: int, status: BookingStatus
) -> Booking | None:
    booking = await session.get(Booking, booking_id)
    if booking:
        booking.status = status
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
        # перекрытие интервалов
        if not (end <= b.start_time or start >= b.end_time):
            return False
    return True


# ---- WorkingHours / Breaks ----

async def get_working_hours(session: AsyncSession, weekday: int) -> WorkingHour | None:
    stmt = select(WorkingHour).where(WorkingHour.weekday == weekday)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_all_working_hours(session: AsyncSession) -> Sequence[WorkingHour]:
    stmt = select(WorkingHour).order_by(WorkingHour.weekday)
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_breaks(session: AsyncSession, weekday: int) -> Sequence[Break]:
    stmt = select(Break).where(Break.weekday == weekday).order_by(Break.start_time)
    result = await session.execute(stmt)
    return result.scalars().all()


# ---- Booking admin ----


async def list_all_bookings(session: AsyncSession) -> Sequence[Booking]:
    stmt = select(Booking).order_by(Booking.booking_date.desc(), Booking.start_time)
    result = await session.execute(stmt)
    return result.scalars().all()


async def list_upcoming_bookings_for_reminders(session: AsyncSession, now: datetime.datetime) -> Sequence[Booking]:
    """Возвращает записи, которые нужно напомнить: confirmed/pending, не в прошлом, без флага reminder_24h или reminder_2h."""
    stmt = select(Booking).where(
        Booking.status.in_([BookingStatus.pending, BookingStatus.confirmed]),
    )
    result = await session.execute(stmt)
    return result.scalars().all()


# ---- Service admin ----


async def create_service(
    session: AsyncSession,
    title: str,
    description: str | None = None,
    price: str | None = None,
    duration: int = 60,
    is_active: bool = True,
    image_path: str | None = None,
) -> Service:
    service = Service(
        title=title,
        description=description,
        price=price,
        duration=duration,
        is_active=is_active,
        image_path=image_path,
    )
    session.add(service)
    await session.flush()
    return service


async def update_service(
    session: AsyncSession,
    service_id: int,
    title: str | None = None,
    description: str | None = None,
    price: str | None = None,
    duration: int | None = None,
    is_active: bool | None = None,
    image_path: str | None = None,
) -> Service | None:
    service = await get_service(session, service_id)
    if not service:
        return None
    if title is not None:
        service.title = title
    if description is not None:
        service.description = description
    if price is not None:
        service.price = price
    if duration is not None:
        service.duration = duration
    if is_active is not None:
        service.is_active = is_active
    if image_path is not None:
        service.image_path = image_path
    await session.flush()
    return service


# ---- Schedule admin ----


async def save_working_hour(
    session: AsyncSession,
    weekday: int,
    start_time: datetime.time,
    end_time: datetime.time,
    is_working: bool,
) -> None:
    wh = await get_working_hours(session, weekday)
    if wh is None:
        wh = WorkingHour(weekday=weekday, start_time=start_time, end_time=end_time, is_working=is_working)
        session.add(wh)
    else:
        wh.start_time = start_time
        wh.end_time = end_time
        wh.is_working = is_working
    await session.flush()


async def save_break(
    session: AsyncSession,
    weekday: int,
    start_time: datetime.time,
    end_time: datetime.time,
) -> Break:
    brk = Break(weekday=weekday, start_time=start_time, end_time=end_time)
    session.add(brk)
    await session.flush()
    return brk


async def remove_break(session: AsyncSession, break_id: int) -> bool:
    brk = await session.get(Break, break_id)
    if not brk:
        return False
    await session.delete(brk)
    await session.flush()
    return True


# ---- Gallery admin ----


async def list_gallery_all(session: AsyncSession) -> Sequence[GalleryItem]:
    stmt = select(GalleryItem).order_by(GalleryItem.created_at.desc())
    result = await session.execute(stmt)
    return result.scalars().all()


async def toggle_gallery_item(session: AsyncSession, item_id: int) -> GalleryItem | None:
    item = await session.get(GalleryItem, item_id)
    if not item:
        return None
    item.is_active = not item.is_active
    await session.flush()
    return item


async def remove_gallery_item(session: AsyncSession, item_id: int) -> bool:
    item = await session.get(GalleryItem, item_id)
    if not item:
        return False
    await session.delete(item)
    await session.flush()
    return True


# ---- Gallery public (unchanged) ----

async def list_gallery(session: AsyncSession) -> Sequence[GalleryItem]:
    stmt = select(GalleryItem).where(GalleryItem.is_active == True).order_by(  # noqa: E712
        GalleryItem.created_at.desc()
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def add_gallery_item(
    session: AsyncSession, file_id: str, caption: str | None = None
) -> GalleryItem:
    item = GalleryItem(file_id=file_id, caption=caption)
    session.add(item)
    await session.flush()
    return item


# ---- Settings ----

async def get_setting(session: AsyncSession, key: str) -> str | None:
    stmt = select(Setting).where(Setting.key == key)
    result = await session.execute(stmt)
    setting = result.scalar_one_or_none()
    return setting.value if setting else None


async def set_setting(session: AsyncSession, key: str, value: str) -> None:
    stmt = select(Setting).where(Setting.key == key)
    result = await session.execute(stmt)
    setting = result.scalar_one_or_none()
    if setting is None:
        setting = Setting(key=key, value=value)
        session.add(setting)
    else:
        setting.value = value
    await session.flush()


# ---- Init ----

async def init_db(session: AsyncSession) -> None:
    # Создаём таблицы
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Проверяем, есть ли услуги (идемпотентно)
    stmt = select(Service)
    result = await session.execute(stmt)
    if result.first() is None:
        await _seed_demo_data(session)


async def _seed_demo_data(session: AsyncSession) -> None:
    """Наполнение демо-данными."""
    services = [
        Service(title="Маникюр без покрытия", description="Классический маникюр с обработкой кутикулы", price="1200 ₽", duration=60, is_active=True),
        Service(title="Маникюр + гель-лак", description="Маникюр с покрытием гель-лаком, долговечность до 4 недель", price="2000 ₽", duration=120, is_active=True),
        Service(title="Снятие + маникюр + покрытие", description="Полный цикл: снятие старого покрытия и новое", price="2200 ₽", duration=135, is_active=True),
        Service(title="Укрепление ногтей", description="Укрепление гелем/акригелем, идеальная длина", price="2400 ₽", duration=150, is_active=True),
        Service(title="Наращивание", description="Наращивание ногтей гелем, любой дизайн по желанию", price="3000 ₽", duration=180, is_active=True),
        Service(title="Дизайн ногтей", description="Френч, стемпинг, рисование — от 200 ₽", price="от 200 ₽", duration=30, is_active=True),
    ]
    session.add_all(services)

    # Рабочие часы: пн–сб 10:00–20:00, вс — выходной
    working_hours = []
    for weekday in range(0, 6):  # 0=пн ... 5=сб
        working_hours.append(
            WorkingHour(weekday=weekday, start_time=datetime.time(10, 0), end_time=datetime.time(20, 0), is_working=True)
        )
    working_hours.append(
        WorkingHour(weekday=6, start_time=datetime.time(0, 0), end_time=datetime.time(0, 0), is_working=False)
    )
    session.add_all(working_hours)

    # Перерыв 14:00–15:00 каждый рабочий день
    for weekday in range(0, 6):
        session.add(Break(weekday=weekday, start_time=datetime.time(14, 0), end_time=datetime.time(15, 0)))

    # Базовые настройки
    default_settings = {
        "studio_name": "NAILÉ",
        "prebooking_notification_24h": "1",
        "prebooking_notification_2h": "1",
        "about_name": "Анна",
        "about_experience": "5 лет",
        "about_specialization": "маникюр, гель-лак, укрепление и дизайн",
        "about_bio": "Верю, что хороший маникюр — это про детали и уют. Работаю в спокойной атмосфере, без суеты и очередей.",
        "contact_address": "Невский проспект, 28, Санкт-Петербург",
        "contact_phone": "+7 (812) 123-45-67",
        "contact_telegram": "@naile_studio",
        "contact_socials": "https://t.me/naile_studio",
        "contact_schedule": "пн–сб 10:00–20:00, вс — выходной",
        "contact_maps_url": "https://yandex.ru/maps/?text=Невский+проспект+28+Санкт-Петербург",
    }
    for key, value in default_settings.items():
        session.add(Setting(key=key, value=value))

    await session.flush()
