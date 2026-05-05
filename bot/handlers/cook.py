"""Обработчики генерации рецептов."""

from __future__ import annotations

import logging
import re
import asyncio

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import Generation, User
from bot.keyboards.inline import get_limit_reached_keyboard, get_main_menu_keyboard, get_recipe_result_keyboard
from bot.services.favorites_service import FavoriteSaveResult, save_last_generated_recipe_to_favorites
from bot.services.openai_service import generate_recipe
from bot.services.rate_limit_service import check_user_cook_rate_limit
from bot.services.recipe_limit_service import consume_recipe_limit, format_limits_text, get_recipe_limits
from bot.services.settings_service import get_json_setting
from bot.utils.texts import (
    COOK_ASK_INGREDIENTS_TEXT,
    COOK_BASE_CONSUMED_TEXT,
    COOK_BONUS_CONSUMED_TEXT,
    COOK_ERROR_TEXT,
    COOK_GENERATING_TEXT,
    COOK_LIMIT_TEXT,
    COOK_POST_TEXT,
    COOK_PREMIUM_CONSUMED_TEXT,
    COOK_REMAINING_TEXT,
    COOK_TIMEOUT_TEXT,
    COOK_RATE_LIMIT_TEXT,
    COOK_STOP_WORDS_TEXT,
    FAVORITE_EXISTS_TEXT,
    FAVORITE_NOT_FOUND_TEXT,
    FAVORITE_SAVED_TEXT,
    MAIN_MENU_TEXT,
)

logger = logging.getLogger(__name__)
router = Router(name="cook")


class CookState(StatesGroup):
    """Группа состояний FSM для генерации рецептов."""

    waiting_ingredients = State()


def _clean_ingredients_input(text: str) -> str:
    """Функция очищает сырой ввод ингредиентов от лишних символов и приводит к нижнему регистру."""
    lowered = text.lower().strip()
    cleaned = re.sub(r"[^a-zа-я0-9,\s-]", " ", lowered, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,")
    return cleaned


def _format_recipe_text(recipe: dict, source_ingredients: str) -> str:
    """Функция форматирует рецепт для ответа пользователю."""
    name = recipe.get("name", "Крысиный рецепт")
    time_minutes = recipe.get("time_minutes", "?")
    difficulty_map = {"easy": "Просто", "medium": "Средне", "hard": "Сложно"}
    difficulty = difficulty_map.get(str(recipe.get("difficulty", "easy")).lower(), "Просто")

    calories = recipe.get("calories", "?")
    proteins = recipe.get("proteins", "?")
    fats = recipe.get("fats", "?")
    carbs = recipe.get("carbs", "?")
    goal_fit = recipe.get("goal_fit", "Подходит под твою цель, двуногий.")
    cooking_tip = str(recipe.get("cooking_tip") or "").strip()

    warnings = recipe.get("warnings") or []
    if isinstance(warnings, str):
        warnings = [warnings]

    normalized_ingredients = []
    for item in recipe.get("ingredients", []):
        text_item = str(item)
        if "соль по вкусу" in text_item.lower():
            text_item = re.sub(r"(?i)соль\s+по\s+вкусу", "соль — щепотка", text_item)
        if "перец по вкусу" in text_item.lower():
            text_item = re.sub(r"(?i)перец\s+по\s+вкусу", "перец — по вкусу", text_item)
        normalized_ingredients.append(text_item)
    ingredients_lines = "\n".join(f"• {item}" for item in normalized_ingredients)
    steps_lines = "\n".join(f"{idx}. {step}" for idx, step in enumerate(recipe.get("steps", []), start=1))

    warning_items = [f"⚠️ {warn}" for warn in warnings if str(warn).strip()]
    warning_block = ("\n" + "\n".join(warning_items) + "\n") if warning_items else ""

    tip_block = f"\n💡 Совет: {cooking_tip}\n" if cooking_tip else ""

    return (
        f"🐀 Смотри, что я собрал из твоих продуктов: {source_ingredients}\n\n"
        f"🍗 {name}\n\n"
        f"⏱️ {time_minutes} минут | 🔥 {difficulty}\n\n"
        "🔥 КБЖУ:\n"
        f"{calories} ккал | 🥩 {proteins} г | 🥑 {fats} г | 🍞 {carbs} г\n\n"
        f"🎯 {goal_fit}\n"
        f"{warning_block}\n---\n\n"
        f"Ингредиенты:\n{ingredients_lines}\n\n---\n\n"
        f"Пошагово:\n{steps_lines}\n\n"
        f"---{tip_block}\n"
        "🐀 Я тут шедевр слепил. Не благодари.\n"
        "Если не зашло — жми «другой рецепт». Я тебе ещё накидаю."
    )


@router.callback_query(F.data == "menu:cook")
async def cook_entry(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик запускает ввод ингредиентов для генерации рецепта."""
    await state.clear()
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.message.answer(COOK_ERROR_TEXT)
            await callback.answer()
            return

        limits = await get_recipe_limits(user, session)
        await session.commit()

    if not limits["can_generate"]:
        await callback.message.answer(COOK_LIMIT_TEXT, reply_markup=get_limit_reached_keyboard())
        await callback.answer()
        return

    await state.set_state(CookState.waiting_ingredients)
    await callback.message.answer(COOK_ASK_INGREDIENTS_TEXT)
    await callback.answer()


@router.message(CookState.waiting_ingredients)
async def cook_generate_from_text(message: Message, state: FSMContext) -> None:
    """Обработчик принимает продукты пользователя и запускает генерацию."""
    cleaned = _clean_ingredients_input(message.text or "")
    if not cleaned:
        await message.answer(COOK_ASK_INGREDIENTS_TEXT)
        return

    await state.update_data(last_ingredients=cleaned)
    await _generate_and_send_recipe(message=message, state=state, ingredients_input=cleaned)


@router.callback_query(F.data == "cook:retry")
async def cook_retry(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик генерирует другой рецепт из тех же ингредиентов."""
    data = await state.get_data()
    ingredients = data.get("last_ingredients")
    if not ingredients:
        await state.set_state(CookState.waiting_ingredients)
        await callback.message.answer(COOK_ASK_INGREDIENTS_TEXT)
        await callback.answer()
        return

    await callback.answer()
    await _generate_and_send_recipe(message=callback.message, state=state, ingredients_input=ingredients)


async def _generate_and_send_recipe(message: Message, state: FSMContext, ingredients_input: str) -> None:
    """Функция выполняет полный цикл генерации рецепта."""
    allowed, _reason = await check_user_cook_rate_limit(message.chat.id)
    if not allowed:
        await message.answer(COOK_RATE_LIMIT_TEXT)
        return

    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == message.chat.id))
        if user is None:
            await message.answer(COOK_ERROR_TEXT)
            return

        limits = await get_recipe_limits(user, session)
        await session.commit()

    if not limits["can_generate"]:
        await message.answer(COOK_LIMIT_TEXT, reply_markup=get_limit_reached_keyboard())
        return

    async with SessionLocal() as session:
        stop_words = await get_json_setting(session, "medical_stop_words", [])
    normalized_input = ingredients_input.lower()
    if any(str(word).lower() in normalized_input for word in stop_words):
        await message.answer(COOK_STOP_WORDS_TEXT)
        return

    await message.bot.send_chat_action(chat_id=message.chat.id, action=ChatAction.TYPING)
    await asyncio.sleep(0.35)
    await message.answer(COOK_GENERATING_TEXT)
    if not limits["is_premium"]:
        await message.answer(
            COOK_REMAINING_TEXT.format(base_left=limits["base_left"], base_total=limits["base_total"], bonus_left=limits["bonus_left"])
        )

    recipe = await generate_recipe(user=user, ingredients_input=ingredients_input)
    if recipe is None:
        logger.error("Recipe generation failed for user %s", user.telegram_id)
        async with SessionLocal() as session:
            last_generation = await session.scalar(
                select(Generation)
                .where(Generation.user_id == message.chat.id)
                .order_by(Generation.created_at.desc())
                .limit(1)
            )
        if last_generation and (last_generation.error_message or "").startswith("timeout:"):
            await message.answer(COOK_TIMEOUT_TEXT)
        else:
            await message.answer(COOK_ERROR_TEXT)
        return

    await state.update_data(last_recipe=recipe)
    await message.answer(_format_recipe_text(recipe, ingredients_input), reply_markup=get_recipe_result_keyboard())

    async with SessionLocal() as session:
        user_for_consume = await session.scalar(select(User).where(User.telegram_id == message.chat.id))
        if user_for_consume is None:
            await message.answer(COOK_ERROR_TEXT)
            return

        mode = await consume_recipe_limit(user_for_consume, session)
        await session.commit()

    if mode == "base":
        await message.answer(COOK_BASE_CONSUMED_TEXT)
    elif mode == "bonus":
        await message.answer(COOK_BONUS_CONSUMED_TEXT)
    elif mode == "premium":
        await message.answer(COOK_PREMIUM_CONSUMED_TEXT)
    else:
        await message.answer(COOK_LIMIT_TEXT, reply_markup=get_limit_reached_keyboard())

    await message.answer(COOK_POST_TEXT)


@router.callback_query(F.data == "cook:favorite")
async def cook_save_favorite(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик сохраняет последний рецепт в избранное."""
    result = await save_last_generated_recipe_to_favorites(callback.from_user.id)
    if result == FavoriteSaveResult.EXISTS:
        await callback.message.answer(FAVORITE_EXISTS_TEXT)
    elif result == FavoriteSaveResult.SAVED:
        await callback.message.answer(FAVORITE_SAVED_TEXT)
    elif result == FavoriteSaveResult.NOT_FOUND:
        await callback.message.answer(FAVORITE_NOT_FOUND_TEXT)
    else:
        await callback.message.answer(COOK_ERROR_TEXT)
    await callback.answer()


@router.callback_query(F.data == "cook:menu")
async def cook_to_menu(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик возвращает в меню и очищает состояние."""
    await state.clear()
    await callback.message.answer(MAIN_MENU_TEXT, reply_markup=get_main_menu_keyboard())
    await callback.answer()
