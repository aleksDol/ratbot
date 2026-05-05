"""Сервис реферальной логики."""

from __future__ import annotations

import secrets
import string
from datetime import datetime, timezone

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.database.models import Referral, User
from bot.services.recipe_limit_service import get_recipe_limits
from bot.services.settings_service import get_int_setting
from bot.utils.texts import (
    REFERRAL_NOTIFY_EARLY,
    REFERRAL_NOTIFY_FIFTH,
    REFERRAL_NOTIFY_LATE,
)


class ReferralService:
    """Класс определяет правила генерации рефкодов и начисления бонусов."""

    _alphabet = string.ascii_letters + string.digits

    async def ensure_referral_code(self, user: User, session: AsyncSession) -> str:
        """Метод гарантирует наличие уникального реферального кода у пользователя."""
        if user.referral_code:
            return user.referral_code

        while True:
            code = "".join(secrets.choice(self._alphabet) for _ in range(10))
            existing = await session.scalar(select(User).where(User.referral_code == code))
            if existing is None:
                user.referral_code = code
                await session.flush()
                return code

    async def resolve_referrer_id_by_code(self, referral_code: str, current_user_id: int, session: AsyncSession) -> int | None:
        """Метод возвращает telegram_id реферера по коду с защитой от self-referral."""
        referrer = await session.scalar(select(User).where(User.referral_code == referral_code))
        if referrer is None:
            return None
        if referrer.telegram_id == current_user_id:
            return None
        return referrer.telegram_id

    async def process_referral_after_onboarding(
        self,
        referred_user: User,
        session: AsyncSession,
        bot: Bot | None = None,
    ) -> None:
        """Метод начисляет реферальные бонусы после завершения онбординга приглашённого пользователя."""
        if not referred_user.onboarding_completed:
            return

        if not referred_user.referrer_id:
            return

        already_processed = await session.scalar(
            select(Referral).where(Referral.referred_id == referred_user.telegram_id)
        )
        if already_processed is not None:
            return

        referrer = await session.scalar(select(User).where(User.telegram_id == referred_user.referrer_id))
        if referrer is None:
            return

        referrer.referral_count += 1
        bonus_first = await get_int_setting(session, "referral_bonus_first", 3)
        bonus_after = await get_int_setting(session, "referral_bonus_after_fifth", 5)
        if referrer.referral_count <= 4:
            bonus = bonus_first
        else:
            bonus = bonus_after

        referrer.bonus_recipes += bonus
        referred_user.bonus_recipes += 3

        session.add(
            Referral(
                referrer_id=referrer.telegram_id,
                referred_id=referred_user.telegram_id,
                bonus_awarded=bonus,
            )
        )
        await session.flush()

        if bot is not None:
            if referrer.referral_count <= 4:
                text = REFERRAL_NOTIFY_EARLY
            elif referrer.referral_count == 5:
                text = REFERRAL_NOTIFY_FIFTH
            else:
                text = REFERRAL_NOTIFY_LATE
            await bot.send_message(chat_id=referrer.telegram_id, text=text)

    async def build_referral_link(self, user: User, bot_username: str, session: AsyncSession) -> str:
        """Метод формирует реферальную ссылку пользователя с кодом."""
        code = await self.ensure_referral_code(user=user, session=session)
        return f"https://t.me/{bot_username}?start=ref_{code}"

    async def build_referral_stats_text(self, user: User, session: AsyncSession) -> str:
        """Метод формирует строку статистики по бонусам и лимитам."""
        limits = await get_recipe_limits(user, session)

        if limits["is_premium"]:
            until = user.premium_until
            until_text = until.strftime("%d.%m.%Y") if until else "неизвестно"
            return (
                "📊 Твоя крысиная статистика:\n\n"
                f"👥 Приглашено друзей: {user.referral_count}\n"
                f"🎁 Бонусных рецептов: {user.bonus_recipes}\n"
                "⭐ Premium активен. Рецепты безлимитные, но друзей всё равно зови — стая лишней не бывает."
            )

        total_left = limits["base_left"] + limits["bonus_left"]
        return (
            "📊 Твоя крысиная статистика:\n\n"
            f"👥 Приглашено друзей: {user.referral_count}\n"
            f"🎁 Бонусных рецептов: {user.bonus_recipes}\n"
            f"🍳 Базовых осталось: {limits['base_left']}/{user.base_recipes}\n"
            f"📦 Всего доступно: {total_left}"
        )


referral_service = ReferralService()
