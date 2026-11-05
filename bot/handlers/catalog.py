"""Каталог услуг."""

from __future__ import annotations

import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

from bot.styles import header

logger = logging.getLogger("naile")
router = Router()


@router.callback_query(F.data == "catalog")
async def show_catalog(cb: CallbackQuery) -> None:
    from bot.keyboards import catalog_kb
    from bot.database.engine import async_session
    from bot.database.repository import list_active_services

    async with async_session() as session:
        services = await list_active_services(session)

    if not services:
        try:
            await cb.message.edit_text(
                "Пока здесь пусто, но мы уже готовим для тебя лучшие предложения 💅",
                reply_markup=_back_kb(),
            )
        except Exception:
            try:
                await cb.message.delete()
            except Exception:
                pass
            await cb.message.answer(
                "Пока здесь пусто, но мы уже готовим для тебя лучшие предложения 💅",
                reply_markup=_back_kb(),
            )
        await cb.answer()
        return

    text = header("Услуги и цены") + "\n\nВыбери услугу, чтобы подробнее узнать о ней:"
    try:
        await cb.message.edit_text(text, reply_markup=catalog_kb(services))
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer(text, reply_markup=catalog_kb(services))
    await cb.answer()


@router.callback_query(F.data.startswith("svc_"))
async def show_service(cb: CallbackQuery) -> None:
    from bot.database.engine import async_session
    from bot.database.repository import get_service
    from bot.keyboards import service_detail_kb

    service_id = int(cb.data.split("_")[1])
    async with async_session() as session:
        service = await get_service(session, service_id)

    if not service:
        await cb.answer("Услуга не найдена", show_alert=True)
        return

    from bot.styles import header, service_card

    caption = service_card(
        title=service.title,
        description=service.description,
        price=service.price,
        duration=service.duration,
    )

    if service.image_path:
        try:
            await cb.message.answer_photo(
                photo=service.image_path,
                caption=caption,
                reply_markup=service_detail_kb(service.id),
            )
            try:
                await cb.message.delete()
            except Exception:
                pass
            await cb.answer()
            return
        except Exception:
            pass

    try:
        await cb.message.edit_text(caption, reply_markup=service_detail_kb(service.id))
    except Exception:
        try:
            await cb.message.delete()
        except Exception:
            pass
        await cb.message.answer(caption, reply_markup=service_detail_kb(service.id))
    await cb.answer()


def _back_kb(target: str = "main_menu"):
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Назад", callback_data=target)]
    ])
