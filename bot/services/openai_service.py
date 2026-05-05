"""Сервис интеграции с OpenAI API."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

from openai import AsyncOpenAI
from openai import APITimeoutError

from bot.config import settings
from bot.database.engine import SessionLocal
from bot.database.models import Generation, User

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Ты — профессиональный нутрициолог и шеф-повар.

Твоя задача — сгенерировать ПРОСТОЙ, РЕАЛИСТИЧНЫЙ и ПРИГОДНЫЙ ДЛЯ ПРИГОТОВЛЕНИЯ рецепт.

Отвечай ТОЛЬКО в JSON.
Без текста вне JSON.

Входные данные:
- ingredients
- goal
- daily_calories
- diagnoses

Требования:
1. Используй максимум ингредиентов пользователя
2. Можно добавить только базовые (соль, масло, специи)
3. Рецепт должен быть:
   - простой
   - без редких продуктов
   - повторяемый дома

Персонализация:
Если goal:
- похудение → до 500 ккал, меньше жиров
- набор → больше белка и калорий
- поддержание → баланс
- просто вкусно → без ограничений

Примеры для goal_fit:
- "Подходит для похудения: умеренная калорийность и достаточно белка для сытости"
- "Отлично подходит для набора: много белка и калорий для роста мышц"
- "Подходит для поддержания веса: сбалансированное КБЖУ без перегруза"
- "Подходит для вкусного ужина: сытно, просто и без лишней возни"

Если diagnoses:
- диабет → избегать сахара и быстрых углеводов
- лактоза → избегать молочки
- гипертония → меньше соли
- панкреатит → избегать жирного

Если есть конфликт:
- НЕ ломай рецепт
- добавь предупреждение в warnings
- предложи замену

КБЖУ:
- приблизительно, но реалистично
- без странных значений

Формат ответа:

{
  "name": "название блюда",
  "time_minutes": 25,
  "difficulty": "easy",
  "calories": 420,
  "proteins": 35,
  "fats": 10,
  "carbs": 45,
  "goal_fit": "короткая фраза с объяснением пользы под цель",
  "is_safe": true,
  "warnings": ["..."],
  "ingredients": ["..."],
  "steps": ["..."],
  "cooking_tip": "короткий полезный совет"
}

ВАЖНО:
- шаги короткие
- шаги должны иногда содержать время (например: 5–7 минут)
- каждый шаг желательно до 120 символов
- без длинных объяснений
- JSON должен быть валидным
""".strip()


class OpenAIService:
    """Класс инкапсулирует обращения к OpenAI API."""

    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        """Метод инициализирует клиент OpenAI и целевую модель."""
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url) if api_key else None
        self.model = model

    @staticmethod
    def _strip_markdown_json(raw_text: str) -> str:
        """Метод удаляет markdown-обёртку вокруг JSON при её наличии."""
        text = raw_text.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:]
        return text.strip()

    async def _request_recipe_json(self, ingredients_input: str, user: User) -> tuple[dict[str, Any] | None, str, int | None, str | None]:
        """Метод делает один запрос к модели и пытается распарсить JSON."""
        diagnoses = user.diagnoses or "[]"
        prompt = (
            f"Профиль пользователя:\n"
            f"goal={user.goal or 'maintain'}\n"
            f"daily_calories={user.daily_calories or 0}\n"
            f"diagnoses={diagnoses}\n\n"
            f"ingredients={ingredients_input}"
        )
        request_payload: dict[str, Any] = {
            "model": self.model,
            "timeout": 25,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        }
        # Для o-серии моделей temperature не поддерживается (кроме дефолта),
        # поэтому передаём её только для совместимых моделей.
        if not self.model.startswith("o"):
            request_payload["temperature"] = 0.7

        response = await self.client.chat.completions.create(**request_payload)
        raw_output = response.choices[0].message.content or ""
        tokens_used = response.usage.total_tokens if response.usage else None
        try:
            parsed = json.loads(self._strip_markdown_json(raw_output))
            if not isinstance(parsed, dict):
                return None, raw_output, tokens_used, "Response JSON is not an object"
            if "goal_fit" not in parsed:
                parsed["goal_fit"] = "Подходит под твою цель, двуногий."
            return parsed, raw_output, tokens_used, None
        except Exception as exc:
            return None, raw_output, tokens_used, str(exc)

    async def generate_recipe(self, user: User, ingredients_input: str) -> dict | None:
        """Метод отправляет запрос в OpenAI и возвращает распарсенный JSON рецепта."""
        if self.client is None:
            logger.error("OpenAI API key is not configured.")
            return None

        start_time = time.perf_counter()
        is_success = False
        recipe_data: dict[str, Any] | None = None
        raw_output = ""
        tokens_used: int | None = None
        error_message: str | None = None

        try:
            try:
                recipe_data, raw_output, tokens_used, error_message = await self._request_recipe_json(ingredients_input, user)
            except APITimeoutError as exc:
                logger.warning("OpenAI timeout on first try for user=%s", user.telegram_id)
                error_message = str(exc)
                recipe_data, raw_output, tokens_used, error_message = await self._request_recipe_json(ingredients_input, user)

            if recipe_data is None:
                recipe_data, raw_output, tokens_used_retry, error_message = await self._request_recipe_json(ingredients_input, user)
                if tokens_used_retry is not None:
                    tokens_used = (tokens_used or 0) + tokens_used_retry

            if recipe_data is None:
                return None

            is_success = True
            return recipe_data
        except APITimeoutError as exc:
            logger.exception("OpenAI timeout after retry")
            error_message = f"timeout: {exc}"
            return None
        except Exception as exc:
            logger.exception("Failed to generate recipe")
            error_message = str(exc)
            return None
        finally:
            generation_time_ms = int((time.perf_counter() - start_time) * 1000)
            async with SessionLocal() as session:
                session.add(
                    Generation(
                        user_id=user.telegram_id,
                        ingredients_input=ingredients_input,
                        recipe_name=(recipe_data or {}).get("name"),
                        recipe_output=raw_output or "",
                        tokens_used=tokens_used,
                        model_used=self.model,
                        generation_time_ms=generation_time_ms,
                        is_success=is_success,
                        error_message=error_message,
                    )
                )
                await session.commit()
            logger.info(
                "generation_saved | user_id=%s | success=%s | model=%s | tokens=%s | time_ms=%s",
                user.telegram_id,
                is_success,
                self.model,
                tokens_used,
                generation_time_ms,
            )


openai_service = OpenAIService(
    api_key=settings.openai_api_key,
    model=settings.openai_model,
    base_url=settings.openai_base_url,
)


async def generate_recipe(user: User, ingredients_input: str) -> dict | None:
    """Функция-обёртка отправляет запрос в OpenAI и возвращает структуру рецепта."""
    return await openai_service.generate_recipe(user=user, ingredients_input=ingredients_input)
