"""Сервис управления премиум-доступом."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import User


def _utc_now() -> datetime:
    """Функция возвращает текущее время в UTC."""
    return datetime.now(timezone.utc)


def is_premium_active(user: User) -> bool:
    """Функция проверяет активность премиума по флагу и дате окончания."""
    if not user.is_premium or user.premium_until is None:
        return False

    now = _utc_now()
    premium_until = user.premium_until
    if premium_until.tzinfo is None:
        now = now.replace(tzinfo=None)

    return premium_until > now


async def deactivate_expired_premium(user: User, session: AsyncSession) -> bool:
    """Функция отключает истёкший премиум и возвращает признак изменения состояния."""
    if user.is_premium and not is_premium_active(user):
        user.is_premium = False
        user.premium_until = None
        await session.commit()
        return True
    return False


async def activate_premium(user: User, session: AsyncSession, days: int, is_trial: bool = False) -> None:
    """Функция активирует премиум на заданное количество дней."""
    now = _utc_now()
    user.is_premium = True
    user.premium_until = now + timedelta(days=days)
    if is_trial:
        user.trial_used = True
    await session.commit()
