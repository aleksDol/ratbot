"""Подключения к PostgreSQL и Redis."""

from collections.abc import AsyncGenerator

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.config import settings


engine = create_async_engine(settings.database_url, echo=False)

SessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

_redis: Redis | None = None


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Генератор возвращает асинхронную сессию SQLAlchemy."""
    async with SessionLocal() as session:
        yield session


def get_redis() -> Redis:
    """Функция возвращает singleton-клиент Redis."""
    global _redis
    if _redis is None:
        _redis = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis


async def close_connections() -> None:
    """Функция корректно закрывает подключения Redis и SQLAlchemy."""
    global _redis
    if _redis is not None:
        await _redis.close()
        _redis = None
    await engine.dispose()
