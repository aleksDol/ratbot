"""Сервис интеграции с ЮKassa."""

from __future__ import annotations

import asyncio
import uuid

from yookassa import Configuration, Payment

from bot.config import settings
from bot.database.models import User


Configuration.account_id = settings.yookassa_shop_id
Configuration.secret_key = settings.yookassa_secret_key


async def create_payment(user: User, amount: int, payment_type: str, bot_username: str) -> dict:
    """Функция создаёт платёж в ЮKassa и возвращает его идентификатор и ссылку подтверждения."""

    def _create() -> dict:
        payload = {
            "amount": {
                "value": str(amount),
                "currency": "RUB",
            },
            "confirmation": {
                "type": "redirect",
                "return_url": f"https://t.me/{bot_username}",
            },
            "capture": True,
            "description": f"ChefRat {payment_type} для user {user.telegram_id}",
            "metadata": {
                "user_id": str(user.telegram_id),
                "type": payment_type,
            },
        }

        payment = Payment.create(payload, str(uuid.uuid4()))
        return {
            "payment_id": payment.id,
            "confirmation_url": payment.confirmation.confirmation_url,
            "raw": payment.json(),
        }

    return await asyncio.to_thread(_create)


def get_payment_amount_by_type(payment_type: str, premium_price: int, trial_price: int) -> int:
    """Функция возвращает сумму платежа по типу покупки."""
    if payment_type == "trial":
        return trial_price
    return premium_price
