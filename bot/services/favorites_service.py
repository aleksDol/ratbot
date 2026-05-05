"""Сервис работы с избранными рецептами."""

from __future__ import annotations

import json
import logging

from sqlalchemy import desc, select

from bot.database.engine import SessionLocal
from bot.database.models import Generation, Recipe

logger = logging.getLogger(__name__)


class FavoriteSaveResult:
    """Коды результата сохранения рецепта в избранное."""

    SAVED = "saved"
    EXISTS = "exists"
    NOT_FOUND = "not_found"
    ERROR = "error"



def _strip_markdown_json(raw_text: str) -> str:
    """Функция удаляет markdown-обёртку вокруг JSON при её наличии."""
    text = raw_text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    return text.strip()


def _normalize_recipe_payload(payload: dict) -> dict:
    """Функция нормализует поля рецепта из Generation для модели Recipe."""
    ingredients_raw = payload.get("ingredients", [])
    normalized_ingredients: list[dict] = []
    for item in ingredients_raw:
        if isinstance(item, dict):
            normalized_ingredients.append(
                {
                    "name": item.get("name", "Ингредиент"),
                    "amount": item.get("amount", ""),
                    "is_user_had": bool(item.get("is_user_had", True)),
                }
            )
        else:
            normalized_ingredients.append({"name": str(item), "amount": "", "is_user_had": True})

    warnings = payload.get("warnings", [])
    if isinstance(warnings, str):
        warnings = [warnings] if warnings.strip() else []
    if not isinstance(warnings, list):
        warnings = []

    steps = payload.get("steps", [])
    if not isinstance(steps, list):
        steps = []

    return {
        "name": payload.get("name", "Крысиный рецепт"),
        "cooking_time_minutes": int(payload.get("time_minutes", payload.get("cooking_time", 0)) or 0),
        "difficulty": str(payload.get("difficulty", "easy")),
        "ingredients": normalized_ingredients,
        "steps": [str(step) for step in steps],
        "calories": int(payload.get("calories", 0) or 0),
        "proteins": float(payload.get("proteins", 0) or 0),
        "fats": float(payload.get("fats", 0) or 0),
        "carbs": float(payload.get("carbs", 0) or 0),
        "suitable_for_diagnoses": bool(payload.get("is_safe", True)),
        "warnings": [str(w) for w in warnings if str(w).strip()],
    }


async def save_last_generated_recipe_to_favorites(user_id: int) -> str:
    """Функция сохраняет последний успешный рецепт пользователя в избранное."""
    try:
        async with SessionLocal() as session:
            generation = await session.scalar(
                select(Generation)
                .where(Generation.user_id == user_id, Generation.is_success.is_(True))
                .order_by(desc(Generation.created_at))
                .limit(1)
            )
            if generation is None:
                return FavoriteSaveResult.NOT_FOUND

            payload = json.loads(_strip_markdown_json(generation.recipe_output or "{}"))
            if not isinstance(payload, dict):
                return FavoriteSaveResult.ERROR

            normalized = _normalize_recipe_payload(payload)
            source_ingredients = generation.ingredients_input or ""

            duplicate = await session.scalar(
                select(Recipe).where(
                    Recipe.user_id == user_id,
                    Recipe.is_favorite.is_(True),
                    Recipe.name == normalized["name"],
                    Recipe.source_ingredients == source_ingredients,
                )
            )
            if duplicate is not None:
                return FavoriteSaveResult.EXISTS

            session.add(
                Recipe(
                    user_id=user_id,
                    name=normalized["name"],
                    cooking_time_minutes=normalized["cooking_time_minutes"],
                    difficulty=normalized["difficulty"],
                    ingredients=normalized["ingredients"],
                    steps=normalized["steps"],
                    calories=normalized["calories"],
                    proteins=normalized["proteins"],
                    fats=normalized["fats"],
                    carbs=normalized["carbs"],
                    is_favorite=True,
                    suitable_for_diagnoses=normalized["suitable_for_diagnoses"],
                    warnings=normalized["warnings"],
                    source_ingredients=source_ingredients,
                )
            )
            await session.commit()
            return FavoriteSaveResult.SAVED
    except Exception:
        logger.exception("Failed to save recipe to favorites")
        return FavoriteSaveResult.ERROR
