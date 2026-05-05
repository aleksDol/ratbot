"""Сервис фонового обслуживания данных."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging

from sqlalchemy import delete

from bot.database.engine import SessionLocal
from bot.database.models import Generation

logger = logging.getLogger(__name__)


async def cleanup_old_generations(days: int = 30) -> int:
    """Функция удаляет старые записи генераций старше заданного срока."""
    threshold = datetime.now(timezone.utc) - timedelta(days=days)
    async with SessionLocal() as session:
        result = await session.execute(delete(Generation).where(Generation.created_at < threshold))
        await session.commit()
        deleted = result.rowcount or 0
        logger.info("cleanup_old_generations | days=%s | deleted=%s", days, deleted)
        return deleted
