"""Админ: галерея."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from bot.database.engine import async_session
from bot.database.repository import (
    add_gallery_item,
    list_gallery_all,
    remove_gallery_item,
    toggle_gallery_item,
)
from bot.handlers.admin._shared import is_admin, _get_user
admin_router = Router()
from bot.keyboards import admin_gallery_kb, admin_kb
from bot.states.admin import AdminGalleryStates
from bot.styles import empty_state

logger = logging.getLogger("naile")


@admin_router.callback_query(F.data == "admin_gallery")
async def admin_gallery(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    async with async_session() as session:
        items = await list_gallery_all(session)
    if not items:
        text = empty_state("Галерея пуста. Добавьте первое фото.")
    else:
        text = f"Галерея: {len(items)} фото"
    await cb.message.edit_text(text, reply_markup=admin_gallery_kb(items))
    await cb.answer()


@admin_router.callback_query(F.data == "admin_gallery_add")
async def admin_gallery_add(cb: CallbackQuery, state) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    await state.set_state(AdminGalleryStates.add)
    await cb.message.edit_text("Отправьте фото для добавления в галерею:")
    await cb.answer()


@admin_router.message(AdminGalleryStates.add)
async def admin_gallery_add_photo(message: Message, state) -> None:
    if not message.photo:
        await message.answer("Пожалуйста, отправьте фото.")
        return
    file_id = message.photo[-1].file_id
    caption = message.caption
    async with async_session() as session:
        await add_gallery_item(session, file_id=file_id, caption=caption)
        await session.commit()
    await state.clear()
    await message.answer("Фото добавлено ✅", reply_markup=admin_kb())


@admin_router.callback_query(F.data.startswith("admin_gallery_toggle_"))
async def admin_gallery_toggle(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    item_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        item = await toggle_gallery_item(session, item_id)
        if not item:
            await cb.answer("Фото не найдено", show_alert=True)
            return
        items = await list_gallery_all(session)
    await cb.answer(f"Фото #{item.id} {'включено' if item.is_active else 'выключено'}")
    await cb.message.edit_reply_markup(reply_markup=admin_gallery_kb(items))


@admin_router.callback_query(F.data.startswith("admin_gallery_delete_"))
async def admin_gallery_delete(cb: CallbackQuery) -> None:
    user = await _get_user(cb)
    if not is_admin(user):
        await cb.answer("Нет доступа", show_alert=True)
        return
    item_id = int(cb.data.split("_")[-1])
    async with async_session() as session:
        ok = await remove_gallery_item(session, item_id)
        if not ok:
            await cb.answer("Фото не найдено", show_alert=True)
            return
        items = await list_gallery_all(session)
    await cb.answer("Фото удалено")
    await cb.message.edit_text(f"Галерея: {len(items)} фото", reply_markup=admin_gallery_kb(items))
