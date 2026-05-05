"""Сервис чтения и изменения динамических настроек бота."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.engine import get_redis
from bot.database.models import BotSetting

SETTINGS_CACHE_PREFIX = "bot_setting:"

DEFAULT_SETTINGS: dict[str, dict[str, Any]] = {
    "free_monthly_limit": {"value": 5, "value_type": "int", "description": "Базовый лимит рецептов в месяц"},
    "referral_bonus_first": {"value": 3, "value_type": "int", "description": "Бонус за 1-4 приглашённого"},
    "referral_bonus_after_fifth": {"value": 5, "value_type": "int", "description": "Бонус с 5-го приглашённого"},
    "premium_monthly_price": {"value": 790, "value_type": "int", "description": "Цена Premium за месяц"},
    "premium_trial_price": {"value": 1, "value_type": "int", "description": "Цена триала"},
    "premium_trial_days": {"value": 3, "value_type": "int", "description": "Длительность триала в днях"},
    "medical_stop_words": {
        "value": [
            "рак",
            "онкология",
            "беременность",
            "почечная недостаточность",
            "лечебная диета",
            "диета от болезни",
        ],
        "value_type": "json",
        "description": "Стоп-темы для медицинских запросов",
    },
}


def _serialize_value(value: Any, value_type: str) -> str:
    """Функция сериализует значение настройки в строку для сохранения в БД."""
    if value_type == "json":
        return json.dumps(value, ensure_ascii=False)
    if value_type == "bool":
        return "true" if bool(value) else "false"
    return str(value)


def _parse_value(raw_value: str, value_type: str, default: Any = None) -> Any:
    """Функция парсит строку из БД в типизированное значение."""
    try:
        if value_type == "int":
            return int(raw_value)
        if value_type == "float":
            return float(raw_value)
        if value_type == "bool":
            return raw_value.strip().lower() in {"1", "true", "yes", "on"}
        if value_type == "json":
            return json.loads(raw_value)
        return raw_value
    except Exception:
        return default


async def _get_cached_value(key: str) -> str | None:
    """Функция возвращает строковое значение настройки из Redis-кэша."""
    try:
        return await get_redis().get(f"{SETTINGS_CACHE_PREFIX}{key}")
    except Exception:
        return None


async def _set_cached_value(key: str, value: str) -> None:
    """Функция сохраняет строковое значение настройки в Redis-кэш."""
    try:
        await get_redis().set(f"{SETTINGS_CACHE_PREFIX}{key}", value, ex=3600)
    except Exception:
        return


async def _delete_cached_value(key: str) -> None:
    """Функция удаляет значение настройки из Redis-кэша."""
    try:
        await get_redis().delete(f"{SETTINGS_CACHE_PREFIX}{key}")
    except Exception:
        return


async def get_setting(session: AsyncSession, key: str, default: Any = None) -> Any:
    """Функция возвращает значение настройки по ключу с учётом типа и fallback."""
    cached = await _get_cached_value(key)
    if cached is not None:
        setting = await session.scalar(select(BotSetting).where(BotSetting.key == key))
        if setting is None:
            return default
        return _parse_value(cached, setting.value_type, default)

    setting = await session.scalar(select(BotSetting).where(BotSetting.key == key))
    if setting is None:
        return default

    await _set_cached_value(key, setting.value)
    return _parse_value(setting.value, setting.value_type, default)


async def set_setting(session: AsyncSession, key: str, value: Any, value_type: str | None = None) -> None:
    """Функция создаёт или обновляет настройку и инвалидирует кэш."""
    setting = await session.scalar(select(BotSetting).where(BotSetting.key == key))
    detected_type = value_type or ("json" if isinstance(value, (list, dict)) else "str")
    serialized = _serialize_value(value, detected_type)

    if setting is None:
        setting = BotSetting(key=key, value=serialized, value_type=detected_type)
        session.add(setting)
    else:
        setting.value = serialized
        setting.value_type = detected_type

    await session.flush()
    await _delete_cached_value(key)


async def get_int_setting(session: AsyncSession, key: str, default: int) -> int:
    """Функция возвращает целочисленную настройку или значение по умолчанию."""
    value = await get_setting(session=session, key=key, default=default)
    try:
        return int(value)
    except Exception:
        return default


async def get_json_setting(session: AsyncSession, key: str, default: Any) -> Any:
    """Функция возвращает JSON-настройку или значение по умолчанию."""
    value = await get_setting(session=session, key=key, default=default)
    return value if isinstance(value, (list, dict)) else default
