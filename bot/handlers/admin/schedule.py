"""Админ: расписание."""

from __future__ import annotations

import datetime
import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from bot.database.engine import async_session
from bot.database.repository import (
    get_all_working_hours,
    get_working_hours,
    save_working_hour,
)
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import admin_schedule_day_kb, admin_schedule_kb
from bot.states.admin import AdminScheduleStates

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_schedule")
async def admin_schedule(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    async with async_session() as session:
        hours = await get_all_working_hours(session)
    text = "<b>Расписание</b>\n\n" + "\n".join(
        f"{h.weekday}: {h.start_time.strftime('%H:%M')}–{h.end_time.strftime('%H:%M')} {'✅' if h.is_working else '❌'}"
        for h in hours
    )
    await cb.message.edit_text(text, reply_markup=admin_schedule_kb())
    await cb.answer()


@admin_router.callback_query(F.data.startswith("admin_schedule_day_"))
async def admin_schedule_day(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    weekday = int(cb.data.split("_")[-1])
    async with async_session() as session:
        wh = await get_working_hours(session, weekday)
    if not wh:
        await cb.answer("День не найден", show_alert=True)
        return
    text = f"<b>День {weekday}</b>\n{wh.start_time.strftime('%H:%M')}–{wh.end_time.strftime('%H:%M')} {'✅' if wh.is_working else '❌'}"
    await cb.message.edit_text(text, reply_markup=admin_schedule_day_kb(weekday, wh.is_working))
    await cb.answer()


@admin_router.callback_query(F.data.startswith("admin_schedule_toggle_"))
async def admin_schedule_toggle(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    weekday = int(cb.data.split("_")[-1])
    async with async_session() as session:
        wh = await get_working_hours(session, weekday)
        if not wh:
            await cb.answer("День не найден", show_alert=True)
            return
        wh.is_working = not wh.is_working
        await session.commit()
    await admin_schedule_day(cb, user)


@admin_router.callback_query(F.data.startswith("admin_schedule_edit_"))
async def admin_schedule_edit(cb: CallbackQuery, state) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    weekday = int(cb.data.split("_")[-1])
    await state.set_state(AdminScheduleStates.waiting_start)
    await state.update_data(weekday=weekday)
    await cb.message.edit_text("Введите начало рабочего дня в формате HH:MM:")
    await cb.answer()


@admin_router.message(AdminScheduleStates.waiting_start)
async def admin_schedule_start(message: Message, state) -> None:
    text = message.text.strip()
    try:
        start_time = datetime.time.fromisoformat(text)
    except ValueError:
        await message.answer("Неверный формат. Введите HH:MM:")
        return
    await state.update_data(start_time=start_time)
    await state.set_state(AdminScheduleStates.waiting_end)
    await message.answer("Введите конец рабочего дня в формате HH:MM:")


@admin_router.message(AdminScheduleStates.waiting_end)
async def admin_schedule_end(message: Message, state) -> None:
    text = message.text.strip()
    try:
        end_time = datetime.time.fromisoformat(text)
    except ValueError:
        await message.answer("Неверный формат. Введите HH:MM:")
        return
    data = await state.get_data()
    weekday = data["weekday"]
    start_time = data["start_time"]
    async with async_session() as session:
        await save_working_hour(session, weekday, start_time, end_time, is_working=True)
        await session.commit()
    await state.clear()
    await message.answer("Расписание обновлено ✅", reply_markup=admin_schedule_kb())
