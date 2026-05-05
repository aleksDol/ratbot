"""Глобальные обработчики ошибок Telegram-бота."""

from __future__ import annotations

import logging
import traceback

from aiogram import Router
from aiogram.types import ErrorEvent

logger = logging.getLogger(__name__)
router = Router(name="errors")


@router.error()
async def global_error_handler(event: ErrorEvent) -> None:
    """Обработчик логирует исключение и отправляет пользователю безопасный ответ."""
    user_id = None
    handler_name = "unknown"

    if getattr(event, "update", None) is not None:
        if getattr(event.update, "message", None) and event.update.message.from_user:
            user_id = event.update.message.from_user.id
            handler_name = "message_handler"
        elif getattr(event.update, "callback_query", None) and event.update.callback_query.from_user:
            user_id = event.update.callback_query.from_user.id
            handler_name = "callback_handler"

    logger.error(
        "Unhandled exception | user_id=%s | handler=%s\n%s",
        user_id,
        handler_name,
        "".join(traceback.format_exception(type(event.exception), event.exception, event.exception.__traceback__)),
    )

    target_message = None
    if getattr(event.update, "message", None):
        target_message = event.update.message
    elif getattr(event.update, "callback_query", None):
        target_message = event.update.callback_query.message

    if target_message is not None:
        await target_message.answer(
            "🐀 Что-то пошло не так, двуногий.\n\nЯ уже разбираюсь. Попробуй ещё раз чуть позже."
        )
