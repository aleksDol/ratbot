"""Сервис управления лимитами генерации рецептов."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import User
from bot.services.premium_service import is_premium_active
from bot.services.settings_service import get_int_setting


def _utc_now() -> datetime:
    """Функция возвращает текущее время в UTC с timezone."""
    return datetime.now(timezone.utc)


def _month_key(dt: datetime) -> tuple[int, int]:
    """Функция возвращает пару год-месяц для сравнения периодов."""
    return dt.year, dt.month


async def reset_monthly_recipes_if_needed(user: User, session: AsyncSession) -> None:
    """Функция сбрасывает used_recipes при наступлении нового месяца."""
    now = _utc_now()

    if user.last_recipes_reset is None:
        user.last_recipes_reset = now
        await session.flush()
        return

    last_reset = user.last_recipes_reset
    if last_reset.tzinfo is None:
        now_compare = now.replace(tzinfo=None)
    else:
        now_compare = now

    if _month_key(last_reset) != _month_key(now_compare):
        user.used_recipes = 0
        user.last_recipes_reset = now
        await session.flush()


async def get_recipe_limits(user: User, session: AsyncSession) -> dict:
    """Функция возвращает агрегированные лимиты пользователя."""
    await reset_monthly_recipes_if_needed(user, session)

    if user.is_premium and not is_premium_active(user):
        user.is_premium = False
        user.premium_until = None
        await session.flush()

    is_premium = is_premium_active(user)

    base_total = await get_int_setting(session, "free_monthly_limit", user.base_recipes)
    user.base_recipes = base_total
    base_used = user.used_recipes
    base_left = max(base_total - base_used, 0)
    bonus_left = max(user.bonus_recipes, 0)

    if is_premium:
        return {
            "is_premium": True,
            "base_total": base_total,
            "base_used": base_used,
            "base_left": base_left,
            "bonus_left": bonus_left,
            "total_left": None,
            "can_generate": True,
        }

    total_left = base_left + bonus_left
    return {
        "is_premium": False,
        "base_total": base_total,
        "base_used": base_used,
        "base_left": base_left,
        "bonus_left": bonus_left,
        "total_left": total_left,
        "can_generate": total_left > 0,
    }


async def consume_recipe_limit(user: User, session: AsyncSession) -> str:
    """Функция списывает один рецепт после успешной генерации."""
    db_user = await session.scalar(select(User).where(User.telegram_id == user.telegram_id).with_for_update())
    if db_user is None:
        return "no_limit"

    limits = await get_recipe_limits(db_user, session)

    if limits["is_premium"]:
        return "premium"

    if limits["base_left"] > 0:
        db_user.used_recipes += 1
        await session.flush()
        return "base"

    if limits["bonus_left"] > 0:
        db_user.bonus_recipes -= 1
        await session.flush()
        return "bonus"

    return "no_limit"


def format_limits_text(limits: dict, premium_until: datetime | None = None) -> str:
    """Функция форматирует информацию по лимитам для отображения пользователю."""
    if limits["is_premium"]:
        until_text = premium_until.strftime("%d.%m.%Y") if premium_until else "неизвестно"
        return f"⭐ Premium активен до: {until_text}\n🍳 Рецепты: безлимит"

    return (
        "🍳 Твой счёт:\n"
        f"Базовые рецепты: {limits['base_left']}/{limits['base_total']} на этот месяц\n"
        f"🎁 Бонусные рецепты: {limits['bonus_left']}\n"
        f"Итого доступно: {limits['total_left']}"
    )


def dev_check_scenarios() -> list[dict]:
    """Функция возвращает ожидаемые результаты контрольных сценариев лимитов."""
    return [
        {"scenario": 1, "expected": "can_generate=True, consume->used_recipes+1"},
        {"scenario": 2, "expected": "can_generate=True, consume->bonus_recipes-1"},
        {"scenario": 3, "expected": "can_generate=False"},
        {"scenario": 4, "expected": "premium active, consume->premium"},
        {"scenario": 5, "expected": "new month => used_recipes reset to 0"},
    ]
