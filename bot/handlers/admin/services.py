"""Админ: услуги."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from bot.database.engine import async_session
from bot.database.models import Service
from bot.database.repository import (
    create_service,
    get_service,
    list_active_services,
    update_service,
)
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import admin_services_kb, admin_kb
from bot.states.admin import AdminServiceStates
from bot.styles import empty_state

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_services")
async def admin_services(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    async with async_session() as session:
        services = await list_active_services(session)
    if not services:
        text = empty_state("Пока нет услуг. Добавьте первую.")
        await cb.message.edit_text(text, reply_markup=admin_services_kb(services))
    else:
        text = "Услуги:"
        await cb.message.edit_text(text, reply_markup=admin_services_kb(services))
    await cb.answer()


@admin_router.callback_query(F.data == "admin_service_add")
async def admin_service_add(cb: CallbackQuery, state) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    await state.set_state(AdminServiceStates.waiting_title)
    await cb.message.edit_text("Введите название новой услуги:")
    await cb.answer()


@admin_router.message(AdminServiceStates.waiting_title)
async def admin_service_title(message: Message, state) -> None:
    await state.update_data(title=message.text.strip())
    await state.set_state(AdminServiceStates.waiting_desc)
    await message.answer("Введите описание (или - чтобы пропустить):")


@admin_router.message(AdminServiceStates.waiting_desc)
async def admin_service_desc(message: Message, state) -> None:
    desc = message.text.strip() if message.text and message.text.strip() != "-" else None
    await state.update_data(description=desc)
    await state.set_state(AdminServiceStates.waiting_price)
    await message.answer("Введите цену (например 1200 ₽ или от 200 ₽):")


@admin_router.message(AdminServiceStates.waiting_price)
async def admin_service_price(message: Message, state) -> None:
    await state.update_data(price=message.text.strip())
    await state.set_state(AdminServiceStates.waiting_duration)
    await message.answer("Введите длительность в минутах (например 60):")


@admin_router.message(AdminServiceStates.waiting_duration)
async def admin_service_duration(message: Message, state) -> None:
    duration_text = message.text.strip()
    if not duration_text.isdigit():
        await message.answer("Длительность должна быть числом. Попробуйте ещё раз:")
        return
    data = await state.get_data()
    async with async_session() as session:
        await create_service(
            session,
            title=data["title"],
            description=data.get("description"),
            price=data.get("price"),
            duration=int(duration_text),
            is_active=True,
        )
        await session.commit()
    await state.clear()
    await message.answer("Услуга добавлена ✅", reply_markup=admin_kb())


@admin_router.callback_query(F.data.startswith("admin_service_toggle_"))
async def admin_service_toggle(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    service_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        service = await get_service(session, service_id)
        if not service:
            await cb.answer("Услуга не найдена", show_alert=True)
            return
        service.is_active = not service.is_active
        await session.commit()
        status = "включена" if service.is_active else "выключена"
        services = await list_active_services(session)
    await cb.answer(f"Услуга {service.title} {status}")
    await cb.message.edit_reply_markup(reply_markup=admin_services_kb(services))
