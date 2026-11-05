"""Галерея работ."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

logger = logging.getLogger("naile")
router = Router()


@router.callback_query(F.data == "gallery")
async def show_gallery(cb: CallbackQuery, state) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import list_gallery
    from bot.keyboards import back_kb

    async with async_session() as session:
        items = await list_gallery(session)

    from bot.styles import empty_state

    if not items:
        text = empty_state(
            "Пока здесь нет работ, но каждое преображение начинается с первой детали ✨",
            "Посмотри, что мы предлагаем в каталоге",
        )
        await cb.message.edit_text(
            text,
            reply_markup=back_kb("catalog"),
        )
        await cb.answer()
        return

    # Запоминаем позицию в state
    await state.update_data(gallery_items=[item.id for item in items], gallery_index=0)
    await _render_gallery_item(cb, items[0])


@router.callback_query(F.data == "gallery_next")
async def gallery_next(cb: CallbackQuery, state) -> None:
    from bot.database.engine import async_session
    from bot.database.models import GalleryItem

    data = await state.get_data()
    ids = data.get("gallery_items", [])
    idx = data.get("gallery_index", 0)
    if not ids:
        await cb.answer("Галерея пуста", show_alert=True)
        return
    idx = (idx + 1) % len(ids)
    await state.update_data(gallery_index=idx)
    async with async_session() as session:
        item = await session.get(GalleryItem, ids[idx])
    await _render_gallery_item(cb, item)


@router.callback_query(F.data == "gallery_prev")
async def gallery_prev(cb: CallbackQuery, state) -> None:
    from bot.database.engine import async_session
    from bot.database.models import GalleryItem

    data = await state.get_data()
    ids = data.get("gallery_items", [])
    idx = data.get("gallery_index", 0)
    if not ids:
        await cb.answer("Галерея пуста", show_alert=True)
        return
    idx = (idx - 1) % len(ids)
    await state.update_data(gallery_index=idx)
    async with async_session() as session:
        item = await session.get(GalleryItem, ids[idx])
    await _render_gallery_item(cb, item)


async def _render_gallery_item(cb: CallbackQuery, item) -> None:
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
    from bot.keyboards import back_kb

    caption = item.caption or "✨"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="←", callback_data="gallery_prev"),
            InlineKeyboardButton(text="→", callback_data="gallery_next"),
        ],
        [InlineKeyboardButton(text="← Назад", callback_data="main_menu")],
    ])
    media = InputMediaPhoto(media=item.file_id, caption=caption)
    try:
        # Try editing if message already has a photo
        if cb.message.photo:
            await cb.message.edit_media(media=media, reply_markup=kb)
        else:
            # First time: send new photo, delete old text message
            await cb.message.answer_photo(photo=item.file_id, caption=caption, reply_markup=kb)
            try:
                await cb.message.delete()
            except Exception:
                pass
    except Exception:
        await cb.message.answer_photo(photo=item.file_id, caption=caption, reply_markup=kb)
    await cb.answer()
