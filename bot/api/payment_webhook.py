"""Webhook-обработчик ЮKassa."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from aiohttp import web
from sqlalchemy import select, text

from bot.database.engine import SessionLocal, get_redis
from bot.database.models import PremiumPayment, User
from bot.services.premium_service import activate_premium
from bot.services.settings_service import get_int_setting
from bot.utils.texts import PREMIUM_MONTHLY_ACTIVATED_TEXT, PREMIUM_TRIAL_ACTIVATED_TEXT

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """Функция возвращает текущее UTC-время."""
    return datetime.now(timezone.utc)


async def yookassa_webhook(request: web.Request) -> web.Response:
    """Обработчик входящих webhook-событий от ЮKassa."""
    payload = await request.json()
    logger.info("YooKassa webhook received from %s: %s", request.remote, payload)

    event = payload.get("event")
    obj = payload.get("object", {})
    payment_id = obj.get("id")
    metadata = obj.get("metadata", {})

    if not payment_id:
        return web.json_response({"ok": False, "error": "payment_id missing"}, status=400)

    async with SessionLocal() as session:
        payment = await session.scalar(select(PremiumPayment).where(PremiumPayment.payment_id == payment_id))
        if payment is None:
            logger.warning("Payment not found for webhook payment_id=%s", payment_id)
            return web.json_response({"ok": True})

        payment.yookassa_raw = payload

        if event == "payment.canceled":
            payment.status = "canceled"
            await session.commit()
            return web.json_response({"ok": True})

        if event != "payment.succeeded":
            await session.commit()
            return web.json_response({"ok": True})

        if payment.status == "succeeded":
            return web.json_response({"ok": True})

        payment.status = "succeeded"
        user_id_from_meta = metadata.get("user_id")
        user_id = int(user_id_from_meta) if user_id_from_meta and str(user_id_from_meta).isdigit() else payment.user_id

        user = await session.scalar(select(User).where(User.telegram_id == user_id))
        if user is None:
            await session.commit()
            return web.json_response({"ok": True})

        if payment.payment_type == "trial":
            trial_days = await get_int_setting(session, "premium_trial_days", 3)
            await activate_premium(user=user, session=session, days=trial_days, is_trial=True)
            period_start = _utc_now()
            period_end = period_start.replace(tzinfo=None) if user.premium_until and user.premium_until.tzinfo is None else user.premium_until
            payment.period_start = period_start
            payment.period_end = period_end
            await session.commit()
            bot = request.app["bot"]
            await bot.send_message(chat_id=user.telegram_id, text=PREMIUM_TRIAL_ACTIVATED_TEXT)
            return web.json_response({"ok": True})

        await activate_premium(user=user, session=session, days=30, is_trial=False)
        period_start = _utc_now()
        period_end = period_start.replace(tzinfo=None) if user.premium_until and user.premium_until.tzinfo is None else user.premium_until
        payment.period_start = period_start
        payment.period_end = period_end
        await session.commit()
        bot = request.app["bot"]
        await bot.send_message(chat_id=user.telegram_id, text=PREMIUM_MONTHLY_ACTIVATED_TEXT)
        return web.json_response({"ok": True})


async def healthcheck(_request: web.Request) -> web.Response:
    """Обработчик проверяет доступность базы и Redis для внешнего healthcheck."""
    db_status = "ok"
    redis_status = "ok"

    try:
        async with SessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "fail"

    try:
        await get_redis().ping()
    except Exception:
        redis_status = "fail"

    status = "ok" if db_status == "ok" and redis_status == "ok" else "degraded"
    return web.json_response({"status": status, "db": db_status, "redis": redis_status})


def create_webhook_app(bot) -> web.Application:
    """Функция создаёт aiohttp-приложение для webhook маршрутов."""
    app = web.Application()
    app["bot"] = bot
    app.router.add_post("/webhook/yookassa", yookassa_webhook)
    app.router.add_get("/health", healthcheck)
    return app
