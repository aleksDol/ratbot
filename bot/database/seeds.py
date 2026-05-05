"""Сиды базы данных."""

import json

from sqlalchemy import select

from bot.config import settings
from bot.database.engine import SessionLocal
from bot.database.models import BotSetting, User
from bot.services.settings_service import DEFAULT_SETTINGS
from bot.utils.texts import START_TEXT


def _build_referral_code(telegram_id: int) -> str:
    """Функция формирует стабильный реферальный код из Telegram ID."""
    return f"rat{telegram_id}"


async def seed_admin() -> None:
    """Функция создаёт администраторов из списка ADMIN_IDS, если их ещё нет."""
    if not settings.admin_ids:
        return

    async with SessionLocal() as session:
        for admin_id in settings.admin_ids:
            stmt = select(User).where(User.telegram_id == admin_id)
            existing_user = await session.scalar(stmt)
            if existing_user:
                continue

            session.add(
                User(
                    telegram_id=admin_id,
                    username=f"admin_{admin_id}",
                    first_name="Шеф",
                    last_name="Крысов",
                    referral_code=_build_referral_code(admin_id),
                )
            )
        await session.commit()


async def seed_defaults() -> None:
    """Функция добавляет дефолтные системные настройки, не перетирая ручные изменения."""
    async with SessionLocal() as session:
        for key, setting_data in DEFAULT_SETTINGS.items():
            exists = await session.scalar(select(BotSetting).where(BotSetting.key == key))
            if exists is not None:
                continue
            session.add(
                BotSetting(
                    key=key,
                    value_type=setting_data["value_type"],
                    value=(
                        json.dumps(setting_data["value"], ensure_ascii=False)
                        if setting_data["value_type"] == "json"
                        else str(setting_data["value"])
                    ),
                    description=setting_data.get("description"),
                )
            )

        welcome_exists = await session.scalar(select(BotSetting).where(BotSetting.key == "welcome_text"))
        if welcome_exists is None:
            session.add(
                BotSetting(
                    key="welcome_text",
                    value=START_TEXT,
                    value_type="str",
                    description="Текст приветствия /start",
                )
            )

        await session.commit()
