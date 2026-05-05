"""Обработчики главного меню."""

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.utils.texts import UNDER_CONSTRUCTION_TEXT

router = Router(name="menu")


@router.callback_query(F.data.in_({"menu:profile"}))
async def menu_stub(callback: CallbackQuery) -> None:
    """Обработчик временно отвечает для всех разделов главного меню."""
    await callback.message.answer(UNDER_CONSTRUCTION_TEXT)
    await callback.answer()
