"""Клавиатуры для клиентской части."""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

from bot.database.models import Service, GalleryItem


def main_menu_reply_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✨ Записаться"), KeyboardButton(text="💅 Услуги и цены")],
            [KeyboardButton(text="📸 Наши работы"), KeyboardButton(text="👩‍🎨 О мастере")],
            [KeyboardButton(text="📍 Контакты"), KeyboardButton(text="📅 Мои записи")],
            [KeyboardButton(text="❓ FAQ")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите раздел...",
    )


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Записаться", callback_data="book")],
        [InlineKeyboardButton(text="💅 Услуги и цены", callback_data="catalog")],
        [InlineKeyboardButton(text="📸 Наши работы", callback_data="gallery")],
        [InlineKeyboardButton(text="👩‍🎨 О мастере", callback_data="about")],
        [InlineKeyboardButton(text="📍 Контакты", callback_data="contacts")],
        [InlineKeyboardButton(text="📅 Мои записи", callback_data="mybookings")],
        [InlineKeyboardButton(text="❓ FAQ", callback_data="faq")],
    ])


def catalog_kb(services: list[Service]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"{s.title} — {s.price}", callback_data=f"svc_{s.id}")]
        for s in services
    ]
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def service_detail_kb(service_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✨ Записаться", callback_data=f"book_svc_{service_id}")],
        [InlineKeyboardButton(text="← Назад", callback_data="catalog")],
    ])


def back_kb(target: str = "main_menu") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data=target)]
    ])


def booking_services_kb(services: list[Service]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"{s.title} — {s.price}", callback_data=f"bsvc_{s.id}")]
        for s in services
    ]
    rows.append([InlineKeyboardButton(text="✖ Отменить", callback_data="cancel_booking")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def booking_dates_kb(dates: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"bdate_{value}")]
        for label, value in dates
    ]
    rows.append([InlineKeyboardButton(text="✖ Отменить", callback_data="cancel_booking")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def booking_times_kb(times: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"btime_{value}")]
        for label, value in times
    ]
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="booking_date")])
    rows.append([InlineKeyboardButton(text="✖ Отменить", callback_data="cancel_booking")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def booking_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data="booking_confirm"),
            InlineKeyboardButton(text="✏️ Изменить", callback_data="booking_edit"),
        ],
        [InlineKeyboardButton(text="✖ Отменить", callback_data="cancel_booking")],
    ])


def booking_phone_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📱 Отправить контакт", callback_data="booking_send_contact")],
        [InlineKeyboardButton(text="✏️ Ввести вручную", callback_data="booking_enter_phone")],
        [InlineKeyboardButton(text="✖ Отменить", callback_data="cancel_booking")],
    ])


def booking_back_kb(target: str = "booking_services") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data=target)]
    ])


# ---- Личный кабинет ----


def my_bookings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
    ])


def my_history_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data="mybookings_back")],
    ])


def booking_item_kb(booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📄 Подробнее", callback_data=f"mybooking_view_{booking_id}")],
    ])


def booking_detail_kb(booking_id: int, can_cancel: bool) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="← Назад", callback_data="mybookings")],
    ]
    if can_cancel:
        rows.insert(0, [InlineKeyboardButton(text="🔄 Перенести", callback_data=f"mybooking_reschedule_{booking_id}")])
        rows.insert(1, [InlineKeyboardButton(text="✖ Отменить запись", callback_data=f"mybooking_cancel_{booking_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def booking_cancel_confirm_kb(booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Да, отменить", callback_data=f"mybooking_cancel_do_{booking_id}")],
        [InlineKeyboardButton(text="Нет, оставить", callback_data=f"mybooking_view_{booking_id}")],
    ])


# ---- Админка ----


def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="📅 Записи", callback_data="admin_bookings")],
        [InlineKeyboardButton(text="💅 Услуги", callback_data="admin_services")],
        [InlineKeyboardButton(text="👥 Клиенты", callback_data="admin_clients")],
        [InlineKeyboardButton(text="🕒 Расписание", callback_data="admin_schedule")],
        [InlineKeyboardButton(text="⚙️ Настройки студии", callback_data="admin_settings")],
        [InlineKeyboardButton(text="📸 Галерея", callback_data="admin_gallery")],
        [InlineKeyboardButton(text="↩️ Главное меню", callback_data="main_menu")],
    ])


def admin_services_kb(services: list[Service]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"{s.title} {'✅' if s.is_active else '❌'}", callback_data=f"admin_service_toggle_{s.id}")]
        for s in services
    ]
    rows.append([InlineKeyboardButton(text="＋ Добавить услугу", callback_data="admin_service_add")])
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_bookings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data="admin")],
    ])


def admin_booking_detail_kb(booking_id: int, status: BookingStatus) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"admin_booking_set_status_{booking_id}_confirmed")],
        [InlineKeyboardButton(text="🏁 Завершено", callback_data=f"admin_booking_set_status_{booking_id}_completed")],
        [InlineKeyboardButton(text="🙈 Неявка", callback_data=f"admin_booking_set_status_{booking_id}_no_show")],
        [InlineKeyboardButton(text="❌ Отменить", callback_data=f"admin_booking_cancel_{booking_id}")],
        [InlineKeyboardButton(text="← Назад", callback_data="admin_bookings")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_clients_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data="admin")],
    ])


def admin_schedule_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Пн", callback_data="admin_schedule_day_0"),
         InlineKeyboardButton(text="Вт", callback_data="admin_schedule_day_1"),
         InlineKeyboardButton(text="Ср", callback_data="admin_schedule_day_2"),
         InlineKeyboardButton(text="Чт", callback_data="admin_schedule_day_3"),
         InlineKeyboardButton(text="Пт", callback_data="admin_schedule_day_4"),
         InlineKeyboardButton(text="Сб", callback_data="admin_schedule_day_5"),
         InlineKeyboardButton(text="Вс", callback_data="admin_schedule_day_6")],
        [InlineKeyboardButton(text="＋ Перерыв", callback_data="admin_schedule_break_add")],
        [InlineKeyboardButton(text="← Назад", callback_data="admin")],
    ])


def admin_schedule_day_kb(weekday: int, is_working: bool) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{'✅ Работает' if is_working else '❌ Выходной'}", callback_data=f"admin_schedule_toggle_{weekday}")],
        [InlineKeyboardButton(text="Изменить время", callback_data=f"admin_schedule_edit_{weekday}")],
        [InlineKeyboardButton(text="← Назад", callback_data="admin_schedule")],
    ])


def admin_settings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Название студии", callback_data="admin_settings_key_studio_name")],
        [InlineKeyboardButton(text="Имя мастера", callback_data="admin_settings_key_about_name")],
        [InlineKeyboardButton(text="Опыт", callback_data="admin_settings_key_about_experience")],
        [InlineKeyboardButton(text="Специализация", callback_data="admin_settings_key_about_specialization")],
        [InlineKeyboardButton(text="Био", callback_data="admin_settings_key_about_bio")],
        [InlineKeyboardButton(text="Адрес", callback_data="admin_settings_key_contact_address")],
        [InlineKeyboardButton(text="Телефон", callback_data="admin_settings_key_contact_phone")],
        [InlineKeyboardButton(text="Telegram", callback_data="admin_settings_key_contact_telegram")],
        [InlineKeyboardButton(text="Соцсети", callback_data="admin_settings_key_contact_socials")],
        [InlineKeyboardButton(text="График", callback_data="admin_settings_key_contact_schedule")],
        [InlineKeyboardButton(text="← Назад", callback_data="admin")],
    ])


def admin_gallery_kb(items: list[GalleryItem]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"#{i.id} {'✅' if i.is_active else '❌'}", callback_data=f"admin_gallery_toggle_{i.id}"),
         InlineKeyboardButton(text="🗑", callback_data=f"admin_gallery_delete_{i.id}")]
        for i in items
    ]
    rows.append([InlineKeyboardButton(text="＋ Добавить фото", callback_data="admin_gallery_add")])
    rows.append([InlineKeyboardButton(text="← Назад", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_confirm_kb(action: str, target_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Да", callback_data=f"admin_confirm_{action}_{target_id}")],
        [InlineKeyboardButton(text="Нет", callback_data="admin_bookings")],
    ])


# ---- Демо-режим ----


def demo_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💅 Каталог", callback_data="demo_catalog")],
        [InlineKeyboardButton(text="📅 Запись", callback_data="demo_booking")],
        [InlineKeyboardButton(text="👤 Личный кабинет", callback_data="demo_lk")],
        [InlineKeyboardButton(text="🛠 Админ-панель", callback_data="demo_admin")],
        [InlineKeyboardButton(text="📸 Галерея", callback_data="demo_gallery")],
        [InlineKeyboardButton(text="🔔 Напоминания", callback_data="demo_reminders")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
    ])
