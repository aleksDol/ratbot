"""Сервис ограничения частоты запросов пользователя."""

from __future__ import annotations

from datetime import datetime, timezone

from bot.database.engine import get_redis


def _now_ts() -> int:
    """Функция возвращает Unix timestamp текущего UTC-времени."""
    return int(datetime.now(timezone.utc).timestamp())


async def check_user_cook_rate_limit(user_id: int) -> tuple[bool, str | None]:
    """Функция проверяет лимиты частоты генераций и временную блокировку."""
    redis = get_redis()
    now = _now_ts()

    block_key = f"user:{user_id}:blocked_until"
    blocked_until_raw = await redis.get(block_key)
    if blocked_until_raw and int(blocked_until_raw) > now:
        return False, "blocked"

    last_key = f"user:{user_id}:last_request"
    last_raw = await redis.get(last_key)
    if last_raw and now - int(last_raw) < 3:
        return False, "too_fast"

    minute_key = f"user:{user_id}:req_counter"
    count = await redis.incr(minute_key)
    if count == 1:
        await redis.expire(minute_key, 60)
    if count >= 10:
        await redis.set(block_key, str(now + 180), ex=180)
        return False, "blocked"

    await redis.set(last_key, str(now), ex=10)
    return True, None
