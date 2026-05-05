"""Обработчики избранного."""

from __future__ import annotations

from uuid import UUID

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import desc, func, select

from bot.database.engine import SessionLocal
from bot.database.models import Recipe
from bot.keyboards.inline import (
    get_favorite_view_keyboard,
    get_favorites_empty_keyboard,
    get_favorites_list_keyboard,
)
from bot.utils.texts import (
    FAVORITES_DELETED_TEXT,
    FAVORITES_EMPTY_TEXT,
    FAVORITES_LIST_TITLE,
    FAVORITES_NOT_FOUND_TEXT,
    FAVORITES_RECIPE_FOOTER,
)

router = Router(name="favorites")
PAGE_SIZE = 5


def _format_favorites_list(recipes: list[Recipe]) -> str:
    """Функция форматирует список избранных рецептов для текущей страницы."""
    lines = []
    for idx, recipe in enumerate(recipes, start=1):
        calories = recipe.calories if recipe.calories is not None else "?"
        lines.append(f"{idx}. 🍽 {recipe.name} — {calories} ккал")
    return FAVORITES_LIST_TITLE.format(items="\n".join(lines))


def _format_favorite_recipe(recipe: Recipe) -> str:
    """Функция форматирует полную карточку сохранённого рецепта."""
    difficulty_map = {"easy": "Просто", "medium": "Средне", "hard": "Сложно"}
    difficulty = difficulty_map.get((recipe.difficulty or "easy").lower(), "Просто")
    time_minutes = recipe.cooking_time_minutes if recipe.cooking_time_minutes is not None else "?"

    proteins = recipe.proteins if recipe.proteins is not None else "?"
    fats = recipe.fats if recipe.fats is not None else "?"
    carbs = recipe.carbs if recipe.carbs is not None else "?"
    calories = recipe.calories if recipe.calories is not None else "?"

    warnings = recipe.warnings or []
    warning_block = ""
    if warnings:
        warning_block = "\n" + "\n".join(f"⚠️ {warn}" for warn in warnings if str(warn).strip()) + "\n"

    ingredients_lines = []
    for item in recipe.ingredients:
        name = item.get("name", "Ингредиент")
        amount = item.get("amount", "")
        suffix = f" — {amount}" if amount else ""
        ingredients_lines.append(f"• {name}{suffix}")

    steps_lines = "\n".join(f"{idx}. {step}" for idx, step in enumerate(recipe.steps, start=1))

    return (
        f"{recipe.name}\n\n"
        f"⏱ {time_minutes} минут | 🔥 {difficulty}\n\n"
        f"КБЖУ:\n"
        f"🔥 {calories} ккал | 🥩 {proteins} г | 🥑 {fats} г | 🍞 {carbs} г\n"
        f"{warning_block}\n"
        f"Ингредиенты:\n" + "\n".join(ingredients_lines) + "\n\n"
        f"Пошагово:\n{steps_lines}\n\n"
        f"{FAVORITES_RECIPE_FOOTER}"
    )


async def _send_favorites_page(callback: CallbackQuery, page: int) -> None:
    """Функция отправляет страницу списка избранных рецептов."""
    page = max(page, 0)
    async with SessionLocal() as session:
        total = await session.scalar(
            select(func.count())
            .select_from(Recipe)
            .where(Recipe.user_id == callback.from_user.id, Recipe.is_favorite.is_(True))
        )
        total = int(total or 0)

        if total == 0:
            await callback.message.answer(FAVORITES_EMPTY_TEXT, reply_markup=get_favorites_empty_keyboard())
            await callback.answer()
            return

        max_page = (total - 1) // PAGE_SIZE
        page = min(page, max_page)

        recipes = list(
            (await session.scalars(
                select(Recipe)
                .where(Recipe.user_id == callback.from_user.id, Recipe.is_favorite.is_(True))
                .order_by(desc(Recipe.created_at))
                .offset(page * PAGE_SIZE)
                .limit(PAGE_SIZE)
            )).all()
        )

    await callback.message.answer(
        _format_favorites_list(recipes),
        reply_markup=get_favorites_list_keyboard(recipes=recipes, page=page, total=total, page_size=PAGE_SIZE),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:favorites")
async def favorites_entry(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел избранных рецептов."""
    await _send_favorites_page(callback, page=0)


@router.callback_query(F.data.startswith("favorites:list:"))
async def favorites_list(callback: CallbackQuery) -> None:
    """Обработчик переключает страницу списка избранного."""
    try:
        page = int((callback.data or "").split(":")[2])
    except (IndexError, ValueError):
        page = 0
    await _send_favorites_page(callback, page=page)


@router.callback_query(F.data.startswith("favorites:view:"))
async def favorites_view(callback: CallbackQuery) -> None:
    """Обработчик показывает детальную карточку рецепта из избранного."""
    try:
        _, _, recipe_id_raw, page_raw = (callback.data or "").split(":")
        recipe_id = UUID(recipe_id_raw)
        page = int(page_raw)
    except (ValueError, IndexError):
        await callback.message.answer(FAVORITES_NOT_FOUND_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        recipe = await session.scalar(
            select(Recipe).where(
                Recipe.id == recipe_id,
                Recipe.user_id == callback.from_user.id,
                Recipe.is_favorite.is_(True),
            )
        )

    if recipe is None:
        await callback.message.answer(FAVORITES_NOT_FOUND_TEXT)
        await callback.answer()
        return

    await callback.message.answer(_format_favorite_recipe(recipe), reply_markup=get_favorite_view_keyboard(recipe.id, page))
    await callback.answer()


@router.callback_query(F.data.startswith("favorites:delete:"))
async def favorites_delete(callback: CallbackQuery) -> None:
    """Обработчик убирает рецепт из избранного без физического удаления."""
    try:
        _, _, recipe_id_raw, page_raw = (callback.data or "").split(":")
        recipe_id = UUID(recipe_id_raw)
        page = int(page_raw)
    except (ValueError, IndexError):
        await callback.message.answer(FAVORITES_NOT_FOUND_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        recipe = await session.scalar(
            select(Recipe).where(
                Recipe.id == recipe_id,
                Recipe.user_id == callback.from_user.id,
                Recipe.is_favorite.is_(True),
            )
        )
        if recipe is None:
            await callback.message.answer(FAVORITES_NOT_FOUND_TEXT)
            await callback.answer()
            return

        recipe.is_favorite = False
        await session.commit()

    await callback.message.answer(FAVORITES_DELETED_TEXT)
    await _send_favorites_page(callback, page=page)


@router.callback_query(F.data.startswith("favorites:back:"))
async def favorites_back(callback: CallbackQuery) -> None:
    """Обработчик возвращает пользователя к списку избранного."""
    try:
        page = int((callback.data or "").split(":")[2])
    except (IndexError, ValueError):
        page = 0
    await _send_favorites_page(callback, page=page)
