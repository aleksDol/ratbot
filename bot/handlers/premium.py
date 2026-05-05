"""Обработчики премиум-доступа."""

from __future__ import annotations

from decimal import Decimal
import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import PremiumPayment, User
from bot.keyboards.inline import (
    get_main_menu_keyboard,
    get_premium_active_keyboard,
    get_premium_back_keyboard,
    get_premium_guest_keyboard,
)
from bot.services.payment_service import create_payment
from bot.services.premium_service import deactivate_expired_premium, is_premium_active
from bot.services.settings_service import get_int_setting
from bot.utils.texts import (
    MAIN_MENU_TEXT,
    PREMIUM_ACTIVE_TEXT,
    PREMIUM_BUY_CREATED_TEXT,
    PREMIUM_FEATURE_SOON_TEXT,
    PREMIUM_GUEST_TEXT,
    PREMIUM_TRIAL_ALREADY_USED_TEXT,
    PREMIUM_TRIAL_CREATED_TEXT,
)

router = Router(name="premium")
logger = logging.getLogger(__name__)


@router.callback_query(F.data == "menu:premium")
async def premium_entry(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел Premium с учётом текущего статуса пользователя."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.message.answer("🐀 Я тебя пока не вижу в базе. Жми /start и погнали.")
            await callback.answer()
            return

        await deactivate_expired_premium(user, session)
        await session.refresh(user)

        if is_premium_active(user):
            until_text = user.premium_until.strftime("%d.%m.%Y") if user.premium_until else "неизвестно"
            premium_price = await get_int_setting(session, "premium_monthly_price", 790)
            await callback.message.answer(
                PREMIUM_ACTIVE_TEXT.format(premium_until=until_text),
                reply_markup=get_premium_active_keyboard(),
            )
        else:
            premium_price = await get_int_setting(session, "premium_monthly_price", 790)
            trial_price = await get_int_setting(session, "premium_trial_price", 1)
            trial_days = await get_int_setting(session, "premium_trial_days", 3)
            free_monthly_limit = await get_int_setting(session, "free_monthly_limit", 5)
            await callback.message.answer(
                PREMIUM_GUEST_TEXT.format(
                    premium_monthly_price=premium_price,
                    premium_trial_price=trial_price,
                    premium_trial_days=trial_days,
                    free_monthly_limit=free_monthly_limit,
                ),
                reply_markup=get_premium_guest_keyboard(
                    trial_available=not user.trial_used,
                    trial_price=trial_price,
                    premium_price=premium_price,
                ),
            )

    await callback.answer()


@router.callback_query(F.data == "premium:trial")
async def premium_trial(callback: CallbackQuery) -> None:
    """Обработчик создаёт trial-платёж ЮKassa и отправляет ссылку подтверждения."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.message.answer("🐀 Я тебя пока не вижу в базе. Жми /start и погнали.")
            await callback.answer()
            return

        if user.trial_used:
            await callback.message.answer(PREMIUM_TRIAL_ALREADY_USED_TEXT, reply_markup=get_premium_back_keyboard())
            await callback.answer()
            return

        trial_price = await get_int_setting(session, "premium_trial_price", 1)
        trial_days = await get_int_setting(session, "premium_trial_days", 3)
        me = await callback.bot.get_me()
        payment_info = await create_payment(user=user, amount=trial_price, payment_type="trial", bot_username=me.username)
        logger.info("payment_created | user_id=%s | type=trial | amount=%s | payment_id=%s", user.telegram_id, trial_price, payment_info["payment_id"])

        session.add(
            PremiumPayment(
                user_id=user.telegram_id,
                payment_id=payment_info["payment_id"],
                amount=Decimal(str(trial_price)),
                status="pending",
                payment_type="trial",
                yookassa_raw=payment_info.get("raw"),
            )
        )
        await session.commit()

    await callback.message.answer(
        PREMIUM_TRIAL_CREATED_TEXT.format(confirmation_url=payment_info["confirmation_url"], trial_price=trial_price, trial_days=trial_days),
        reply_markup=get_premium_back_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "premium:buy")
async def premium_buy(callback: CallbackQuery) -> None:
    """Обработчик создаёт месячный платёж ЮKassa и отправляет ссылку подтверждения."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == callback.from_user.id))
        if user is None:
            await callback.message.answer("🐀 Я тебя пока не вижу в базе. Жми /start и погнали.")
            await callback.answer()
            return

        premium_price = await get_int_setting(session, "premium_monthly_price", 790)
        me = await callback.bot.get_me()
        payment_info = await create_payment(user=user, amount=premium_price, payment_type="monthly", bot_username=me.username)
        logger.info("payment_created | user_id=%s | type=monthly | amount=%s | payment_id=%s", user.telegram_id, premium_price, payment_info["payment_id"])

        session.add(
            PremiumPayment(
                user_id=user.telegram_id,
                payment_id=payment_info["payment_id"],
                amount=Decimal(str(premium_price)),
                status="pending",
                payment_type="monthly",
                yookassa_raw=payment_info.get("raw"),
            )
        )
        await session.commit()

    await callback.message.answer(
        PREMIUM_BUY_CREATED_TEXT.format(confirmation_url=payment_info["confirmation_url"], premium_monthly_price=premium_price),
        reply_markup=get_premium_back_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.in_({"premium:day", "premium:week", "premium:shopping"}))
async def premium_feature_soon(callback: CallbackQuery) -> None:
    """Обработчик отвечает про premium-фичи, которые пока в разработке."""
    await callback.message.answer(PREMIUM_FEATURE_SOON_TEXT, reply_markup=get_premium_active_keyboard())
    await callback.answer()


@router.callback_query(F.data == "premium:menu")
async def premium_back_to_menu(callback: CallbackQuery) -> None:
    """Обработчик возвращает пользователя в главное меню."""
    await callback.message.answer(MAIN_MENU_TEXT, reply_markup=get_main_menu_keyboard())
    await callback.answer()
