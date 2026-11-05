"""Планировщик напоминаний APScheduler."""

from __future__ import annotations

import datetime
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from aiogram import Bot

_bot_instance: Bot | None = None

from bot.config import settings
from bot.database.engine import async_session
from bot.database.models import Booking, BookingStatus
from bot.database.repository import list_upcoming_bookings_for_reminders
from bot.services import notifications

logger = logging.getLogger("naile")

scheduler = AsyncIOScheduler(timezone=settings.TIMEZONE)


def _get_timezone():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(settings.TIMEZONE)
    except Exception:
        return datetime.timezone(datetime.timedelta(hours=3))


def _booking_dt(booking: Booking) -> datetime.datetime:
    return datetime.datetime.combine(
        booking.booking_date,
        booking.start_time,
        tzinfo=_get_timezone(),
    )


async def _check_reminders() -> None:
    now = datetime.datetime.now(_get_timezone())
    async with async_session() as session:
        bookings = await list_upcoming_bookings_for_reminders(session, now)
        for booking in bookings:
            try:
                if booking.status not in (BookingStatus.pending, BookingStatus.confirmed):
                    continue
                bdt = _booking_dt(booking)
                delta = bdt - now
                if delta <= datetime.timedelta(0):
                    continue
                if delta <= datetime.timedelta(hours=2) and not booking.reminder_2h_sent:
                    b = await session.get(Booking, booking.id)
                    if not b or b.status not in (BookingStatus.pending, BookingStatus.confirmed) or b.reminder_2h_sent:
                        continue
                    b.reminder_2h_sent = True
                    await session.commit()
                    text = (
                        f"🔔 <b>Напоминание за 2 часа</b>\n\n"
                        f"У вас запись #{booking.id}:\n"
                        f"Дата: {booking.booking_date.isoformat()}\n"
                        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n\n"
                        "Ждём вас ✨"
                    )
                    if _bot_instance:
                        await notifications._safe_send(_bot_instance, booking.user.telegram_id, text)
                    continue
                if delta <= datetime.timedelta(hours=24) and not booking.reminder_24h_sent:
                    b = await session.get(Booking, booking.id)
                    if not b or b.status not in (BookingStatus.pending, BookingStatus.confirmed) or b.reminder_24h_sent:
                        continue
                    b.reminder_24h_sent = True
                    await session.commit()
                    text = (
                        f"🔔 <b>Напоминание за 24 часа</b>\n\n"
                        f"У вас запись #{booking.id}:\n"
                        f"Дата: {booking.booking_date.isoformat()}\n"
                        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n\n"
                        "Ждём вас ✨"
                    )
                    if _bot_instance:
                        await notifications._safe_send(_bot_instance, booking.user.telegram_id, text)
            except Exception as exc:
                logger.exception("Ошибка проверки напоминания для booking %s: %s", booking.id, exc)


def start_scheduler(bot: Bot | None = None) -> None:
    global _bot_instance
    _bot_instance = bot
    scheduler.add_job(
        _check_reminders,
        trigger=IntervalTrigger(minutes=5),
        id="reminder_check",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Планировщик напоминаний запущен")
