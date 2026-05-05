"""Базовые сущности SQLAlchemy."""

from sqlalchemy.ext.asyncio import AsyncAttrs, AsyncEngine
from sqlalchemy.orm import DeclarativeBase


class Base(AsyncAttrs, DeclarativeBase):
    """Базовый декларативный класс для всех ORM-моделей."""


def _load_models() -> None:
    """Функция импортирует модели для регистрации метаданных."""
    from bot.database import models  # noqa: F401


async def init_db(engine: AsyncEngine) -> None:
    """Функция создаёт таблицы в базе данных для локальной разработки."""
    _load_models()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db(engine: AsyncEngine) -> None:
    """Функция удаляет таблицы в базе данных для тестовых сценариев."""
    _load_models()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
