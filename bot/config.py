"""Конфигурация приложения."""

from dataclasses import dataclass
import os
from typing import List

from dotenv import load_dotenv


load_dotenv()


@dataclass(slots=True)
class Settings:
    """Класс для хранения настроек приложения из переменных окружения."""

    bot_token: str
    database_url: str
    postgres_user: str
    postgres_password: str
    postgres_db: str
    postgres_host: str
    postgres_port: int
    redis_host: str
    redis_port: int
    openai_api_key: str
    openai_model: str
    openai_base_url: str
    yookassa_shop_id: str
    yookassa_secret_key: str
    webhook_host: str
    webhook_port: int
    admin_ids: List[int]

    @property
    def redis_url(self) -> str:
        """Метод возвращает URL для подключения к Redis."""
        return f"redis://{self.redis_host}:{self.redis_port}/0"


def _parse_admin_ids(raw_value: str) -> List[int]:
    """Функция преобразует строку с ID админов в список целых чисел."""
    if not raw_value.strip():
        return []
    return [int(item.strip()) for item in raw_value.split(",") if item.strip()]


def _build_database_url(
    database_url: str,
    postgres_user: str,
    postgres_password: str,
    postgres_host: str,
    postgres_port: int,
    postgres_db: str,
) -> str:
    """Функция возвращает DATABASE_URL из env или собирает его из параметров PostgreSQL."""
    if database_url.strip():
        return database_url.strip()

    return (
        f"postgresql+asyncpg://{postgres_user}:{postgres_password}"
        f"@{postgres_host}:{postgres_port}/{postgres_db}"
    )


def load_settings() -> Settings:
    """Функция загружает и валидирует настройки приложения."""
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    postgres_user = os.getenv("POSTGRES_USER", "chefrat").strip()
    postgres_password = os.getenv("POSTGRES_PASSWORD", "").strip()
    postgres_db = os.getenv("POSTGRES_DB", "chefrat").strip()
    postgres_host = os.getenv("POSTGRES_HOST", "postgres").strip()
    postgres_port = int(os.getenv("POSTGRES_PORT", "5432"))
    redis_host = os.getenv("REDIS_HOST", "redis").strip()
    redis_port = int(os.getenv("REDIS_PORT", "6379"))

    database_url = _build_database_url(
        database_url=os.getenv("DATABASE_URL", ""),
        postgres_user=postgres_user,
        postgres_password=postgres_password,
        postgres_host=postgres_host,
        postgres_port=postgres_port,
        postgres_db=postgres_db,
    )

    settings = Settings(
        bot_token=bot_token,
        database_url=database_url,
        postgres_user=postgres_user,
        postgres_password=postgres_password,
        postgres_db=postgres_db,
        postgres_host=postgres_host,
        postgres_port=postgres_port,
        redis_host=redis_host,
        redis_port=redis_port,
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o").strip(),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.proxyapi.ru/openai/v1").strip(),
        yookassa_shop_id=os.getenv("YOOKASSA_SHOP_ID", "").strip(),
        yookassa_secret_key=os.getenv("YOOKASSA_SECRET_KEY", "").strip(),
        webhook_host=os.getenv("WEBHOOK_HOST", "0.0.0.0").strip(),
        webhook_port=int(os.getenv("WEBHOOK_PORT", "8000")),
        admin_ids=_parse_admin_ids(os.getenv("ADMIN_IDS", "")),
    )

    if not settings.bot_token:
        raise ValueError("Переменная BOT_TOKEN обязательна.")

    if not settings.database_url:
        raise ValueError("Переменная DATABASE_URL обязательна.")

    return settings


settings = load_settings()
