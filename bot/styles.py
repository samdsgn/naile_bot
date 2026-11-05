"""Визуальные блоки для интерфейса NAILÉ."""

from __future__ import annotations

from bot.database.models import BookingStatus


def header(text: str) -> str:
    return f"<b>{text}</b>"


def divider(char: str = "─") -> str:
    return f"\n{char * 24}\n"


def card(title: str, body: str) -> str:
    return f"<b>{title}</b>\n{body}"


def price_tag(price: str | None) -> str:
    if not price:
        return ""
    return f"💰 {price}"


def duration_tag(minutes: int) -> str:
    return f"⏱ {minutes} мин."


def status_badge(status: BookingStatus) -> str:
    mapping = {
        BookingStatus.pending: "⏳ Ожидает",
        BookingStatus.confirmed: "✅ Подтверждено",
        BookingStatus.cancelled: "❌ Отменено",
        BookingStatus.completed: "🏁 Завершено",
        BookingStatus.no_show: "🙈 Неявка",
    }
    return mapping.get(status, str(status.value))


def empty_state(
    text: str,
    action_text: str | None = None,
    action_callback: str | None = None,
) -> str:
    msg = f"✨ {text}"
    if action_text:
        msg += f"\n\n👉 {action_text}"
    return msg


def booking_summary(
    booking_id: int,
    service_title: str,
    booking_date: str,
    start_time: str,
    end_time: str,
    price: str | None,
    status: BookingStatus,
    name: str,
) -> str:
    return (
        f"<b>Запись #{booking_id}</b>\n"
        f"Услуга: {service_title}\n"
        f"Дата: {booking_date}\n"
        f"Время: {start_time}–{end_time}\n"
        f"{price_tag(price) if price else ''}\n"
        f"Статус: {status_badge(status)}\n"
        f"Клиент: {name}"
    )


def service_card(
    title: str,
    description: str | None,
    price: str | None,
    duration: int,
) -> str:
    parts = [f"<b>{title}</b>"]
    if description:
        parts.append(description)
    parts.append(price_tag(price))
    parts.append(duration_tag(duration))
    return "\n".join(parts)
