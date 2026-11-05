"""Уведомления для клиента и мастера."""

from __future__ import annotations

import logging
from typing import Sequence

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter, TelegramNetworkError

from bot.config import settings
from bot.database.models import Booking, BookingStatus, Service, User

logger = logging.getLogger("naile")


async def _safe_send(bot: Bot, chat_id: int, text: str) -> None:
    if bot is None:
        logger.warning("Bot is None, cannot send message to %s", chat_id)
        return
    try:
        await bot.send_message(chat_id=chat_id, text=text)
    except TelegramRetryAfter as exc:
        logger.warning("Telegram retry after %s: %s", exc.retry_after, exc)
    except TelegramBadRequest as exc:
        logger.warning("Не удалось отправить сообщение пользователю %s: %s", chat_id, exc)
    except TelegramNetworkError as exc:
        logger.warning("Сетевая ошибка при отправке пользователю %s: %s", chat_id, exc)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Неизвестная ошибка отправки пользователю %s: %s", chat_id, exc)


async def notify_master_new_booking(bot: Bot, booking: Booking, user: User, service: Service | None) -> None:
    text = (
        f"<b>Новая запись #{booking.id}</b>\n"
        f"Клиент: {user.name or user.telegram_id}\n"
        f"Телефон: {user.phone or '—'}\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n"
        f"Стоимость: {service.price if service else '—'}"
    )
    await _safe_send(bot, settings.MASTER_TELEGRAM_ID, text)


async def notify_client_booking_created(bot: Bot, booking: Booking, user: User, service: Service | None) -> None:
    text = (
        f"<b>ВАША ЗАПИСЬ #{booking.id}</b>\n\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n"
        f"Продолжительность: {service.duration if service else '?'} мин.\n"
        f"Стоимость: {service.price if service else '—'}\n"
        f"Имя: {user.name or '—'}\n"
        f"Телефон: {user.phone or '—'}\n\n"
        "Если нужно отменить или изменить запись — напишите, пожалуйста, заранее."
    )
    await _safe_send(bot, user.telegram_id, text)


async def notify_client_booking_cancelled(bot: Bot, booking: Booking, user: User, service: Service | None) -> None:
    text = (
        f"❌ <b>Запись #{booking.id} отменена</b>\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n\n"
        "Если это ошибка — напишите, пожалуйста, сразу."
    )
    await _safe_send(bot, user.telegram_id, text)


async def notify_master_booking_cancelled(bot: Bot, booking: Booking, user: User, service: Service | None) -> None:
    text = (
        f"❌ <b>Запись #{booking.id} отменена</b>\n"
        f"Клиент: {user.name or user.telegram_id}\n"
        f"Телефон: {user.phone or '—'}\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}"
    )
    await _safe_send(bot, settings.MASTER_TELEGRAM_ID, text)


async def notify_master_booking_status_changed(
    bot: Bot, booking: Booking, user: User, service: Service | None, new_status: BookingStatus
) -> None:
    emoji = {
        BookingStatus.confirmed: "✅",
        BookingStatus.completed: "🏁",
        BookingStatus.no_show: "🙈",
        BookingStatus.cancelled: "❌",
    }.get(new_status, "ℹ️")
    text = (
        f"{emoji} <b>Статус записи #{booking.id} изменён: {new_status.value}</b>\n"
        f"Клиент: {user.name or user.telegram_id}\n"
        f"Телефон: {user.phone or '—'}\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}"
    )
    await _safe_send(bot, settings.MASTER_TELEGRAM_ID, text)


async def notify_client_reminder(bot: Bot, booking: Booking, user: User, service: Service | None, when: str) -> None:
    text = (
        f"🔔 <b>Напоминание {when}</b>\n\n"
        f"У вас запись #{booking.id}:\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}\n\n"
        "Ждём вас ✨"
    )
    await _safe_send(bot, user.telegram_id, text)


async def notify_master_reminder(bot: Bot, booking: Booking, user: User, service: Service | None, when: str) -> None:
    text = (
        f"🔔 <b>Напоминание {when}</b>\n\n"
        f"Запись #{booking.id}:\n"
        f"Клиент: {user.name or user.telegram_id}\n"
        f"Телефон: {user.phone or '—'}\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Дата: {booking.booking_date.isoformat()}\n"
        f"Время: {booking.start_time.strftime('%H:%M')}–{booking.end_time.strftime('%H:%M')}"
    )
    await _safe_send(bot, settings.MASTER_TELEGRAM_ID, text)
