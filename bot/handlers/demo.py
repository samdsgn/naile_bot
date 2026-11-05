"""Демонстрационный тур по боту NAILÉ."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from bot.styles import empty_state, header

logger = logging.getLogger("naile")
router = Router()


@router.message(Command("demo"))
async def demo_menu(message: Message) -> None:
    text = header("Демонстрационный режим NAILÉ") + "\n\nВыберите раздел, чтобы посмотреть пример:"
    from bot.keyboards import demo_kb

    await message.answer(text, reply_markup=demo_kb())


@router.callback_query(F.data == "demo")
async def demo_menu_cb(cb: CallbackQuery) -> None:
    text = header("Демонстрационный режим NAILÉ") + "\n\nВыберите раздел, чтобы посмотреть пример:"
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()


@router.callback_query(F.data == "demo_catalog")
async def demo_catalog(cb: CallbackQuery) -> None:
    text = (
        header("Каталог услуг")
        + "\n\n"
        + "Пример карточки услуги:\n"
        + "• Название: Маникюр + гель-лак\n"
        + "• Цена: 2000 ₽\n"
        + "• Длительность: 120 мин.\n\n"
        + "В реальном боте здесь фото, описание и кнопка «Записаться»."
    )
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()


@router.callback_query(F.data == "demo_booking")
async def demo_booking(cb: CallbackQuery) -> None:
    text = (
        header("Запись")
        + "\n\n"
        + "Пример шагов записи:\n"
        + "1. Выбор услуги\n"
        + "2. Выбор даты\n"
        + "3. Выбор времени\n"
        + "4. Имя и телефон\n"
        + "5. Подтверждение\n\n"
        + "В реальном боте это живой FSM-сценарий с проверкой свободных слотов."
    )
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()


@router.callback_query(F.data == "demo_lk")
async def demo_lk(cb: CallbackQuery) -> None:
    text = (
        header("Личный кабинет")
        + "\n\n"
        + "Пример карточки записи:\n"
        + "✅ #1 12.11.2026 14:00–16:00\n"
        + "Услуга: Маникюр + гель-лак\n"
        + "Стоимость: 2000 ₽\n"
        + "Статус: Подтверждено\n\n"
        + "В реальном боте здесь вкладки «Предстоящие» и «История», отмена записи."
    )
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()


@router.callback_query(F.data == "demo_admin")
async def demo_admin(cb: CallbackQuery) -> None:
    text = (
        header("Админ-панель")
        + "\n\n"
        + "Пример статистики:\n"
        + "• Всего записей: 12\n"
        + "• Сегодня: 2\n"
        + "• За 7 дней: 8\n"
        + "• Клиенты: 5\n"
        + "• Отмены: 1\n"
        + "• Завершено: 9\n"
        + "• Неявки: 0\n"
        + "• Выручка: 18000 ₽\n\n"
        + "В реальном боте здесь полное управление записями, услугами, расписанием и галереей."
    )
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()


@router.callback_query(F.data == "demo_gallery")
async def demo_gallery(cb: CallbackQuery) -> None:
    text = (
        header("Галерея")
        + "\n\n"
        + "Пример работы:\n"
        + "Фото работы мастера с подписью.\n"
        + "Переключение вперёд/назад.\n\n"
        + "В реальном боте здесь загруженные работы в формате Telegram file_id."
    )
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()


@router.callback_query(F.data == "demo_reminders")
async def demo_reminders(cb: CallbackQuery) -> None:
    text = (
        header("Напоминания")
        + "\n\n"
        + "Примеры сообщений:\n"
        + "🔔 Напоминание за 24 часа\n"
        + "У вас запись #1:\n"
        + "Дата: 2026-11-12\n"
        + "Время: 14:00–16:00\n\n"
        + "🔔 Напоминание за 2 часа\n"
        + "У вас запись #1: ...\n\n"
        + "В реальном боте напоминания отправляются автоматически через APScheduler."
    )
    from bot.keyboards import demo_kb

    await cb.message.edit_text(text, reply_markup=demo_kb())
    await cb.answer()
