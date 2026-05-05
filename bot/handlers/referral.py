"""Обработчики реферальной программы."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import User
from bot.keyboards.inline import get_main_menu_keyboard, get_referral_menu_keyboard
from bot.services.recipe_limit_service import get_recipe_limits
from bot.services.referral_service import referral_service
from bot.services.settings_service import get_int_setting
from bot.utils.texts import (
    MAIN_MENU_TEXT,
    REFERRAL_OVERVIEW_TEXT,
    REFERRAL_SHARE_TEXT,
)

router = Router(name="referral")


async def _build_overview(callback: CallbackQuery) -> str:
    """Функция формирует текст реферального раздела для пользователя."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            return "🐀 Я тебя пока не вижу в базе. Жми /start и погнали."

        await referral_service.ensure_referral_code(user=user, session=session)
        limits = await get_recipe_limits(user=user, session=session)

        me = await callback.bot.get_me()
        link = await referral_service.build_referral_link(user=user, bot_username=me.username, session=session)

        base_left = limits["base_left"]
        total_left = "безлимит" if limits["is_premium"] else str(base_left + user.bonus_recipes)
        referral_bonus_first = await get_int_setting(session, "referral_bonus_first", 3)
        referral_bonus_after_fifth = await get_int_setting(session, "referral_bonus_after_fifth", 5)
        await session.commit()

    return REFERRAL_OVERVIEW_TEXT.format(
        referral_link=link,
        referral_count=user.referral_count,
        bonus_recipes=user.bonus_recipes,
        total_left=total_left,
        referred_bonus=3,
        referral_bonus_first=referral_bonus_first,
        referral_bonus_after_fifth=referral_bonus_after_fifth,
    )


@router.callback_query(F.data == "menu:referral")
async def referral_entry(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел реферальной программы."""
    text = await _build_overview(callback)
    await callback.message.answer(text, reply_markup=get_referral_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "referral:share")
async def referral_share(callback: CallbackQuery) -> None:
    """Обработчик показывает пользователю готовый текст для шаринга ссылки."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.message.answer("🐀 Я тебя пока не вижу в базе. Жми /start и погнали.")
            await callback.answer()
            return

        me = await callback.bot.get_me()
        link = await referral_service.build_referral_link(user=user, bot_username=me.username, session=session)
        await session.commit()

    await callback.message.answer(REFERRAL_SHARE_TEXT.format(referral_link=link))
    await callback.answer()


@router.callback_query(F.data == "referral:stats")
async def referral_stats(callback: CallbackQuery) -> None:
    """Обработчик показывает подробную статистику реферальной программы."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.message.answer("🐀 Я тебя пока не вижу в базе. Жми /start и погнали.")
            await callback.answer()
            return

        text = await referral_service.build_referral_stats_text(user=user, session=session)
        await session.commit()

    await callback.message.answer(text, reply_markup=get_referral_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "referral:menu")
async def referral_back_to_menu(callback: CallbackQuery) -> None:
    """Обработчик возвращает пользователя из рефералки в главное меню."""
    await callback.message.answer(MAIN_MENU_TEXT, reply_markup=get_main_menu_keyboard())
    await callback.answer()
