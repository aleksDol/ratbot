"""Middleware для проверки прохождения онбординга."""

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, TelegramObject
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import User
from bot.keyboards.inline import get_start_keyboard
from bot.services.settings_service import get_setting
from bot.utils.texts import BLOCKED_USER_TEXT, START_TEXT


class AuthMiddleware(BaseMiddleware):
    """Middleware ограничивает доступ к разделам до завершения онбординга."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        """Метод проверяет статус онбординга и пропускает либо блокирует событие."""
        user_id = self._extract_user_id(event)
        if user_id is None:
            return await handler(event, data)

        state: FSMContext | None = data.get("state")
        if state is not None and await state.get_state() is not None:
            return await handler(event, data)

        if self._is_allowed_without_onboarding(event):
            return await handler(event, data)

        async with SessionLocal() as session:
            user = await session.scalar(select(User).where(User.telegram_id == user_id))

        if user and user.is_blocked and not self._is_allowed_admin(event):
            blocked_message = self._extract_message(event)
            if blocked_message is not None:
                await blocked_message.answer(BLOCKED_USER_TEXT)
            if isinstance(event, CallbackQuery):
                await event.answer()
            return None

        if user and user.onboarding_completed:
            return await handler(event, data)

        message = self._extract_message(event)
        if message is not None:
            async with SessionLocal() as session:
                welcome_text = await get_setting(session, "welcome_text", START_TEXT)
            await message.answer(welcome_text, reply_markup=get_start_keyboard())

        if isinstance(event, CallbackQuery):
            await event.answer()

        return None

    @staticmethod
    def _extract_user_id(event: TelegramObject) -> int | None:
        """Метод извлекает Telegram ID пользователя из события."""
        if isinstance(event, Message) and event.from_user:
            return event.from_user.id
        if isinstance(event, CallbackQuery) and event.from_user:
            return event.from_user.id
        return None

    @staticmethod
    def _extract_message(event: TelegramObject) -> Message | None:
        """Метод возвращает объект сообщения из события при наличии."""
        if isinstance(event, Message):
            return event
        if isinstance(event, CallbackQuery):
            return event.message
        return None

    @staticmethod
    def _is_allowed_without_onboarding(event: TelegramObject) -> bool:
        """Метод определяет события, разрешённые до завершения онбординга."""
        if isinstance(event, Message):
            text = (event.text or "").strip()
            return text.startswith("/start") or text.startswith("/admin")

        if isinstance(event, CallbackQuery):
            data = event.data or ""
            allowed_prefixes = ("onboarding:", "gender:", "goal:", "diagnosis:", "admin:")
            return data.startswith(allowed_prefixes)

        return True

    @staticmethod
    def _is_allowed_admin(event: TelegramObject) -> bool:
        """Метод определяет события админки, доступные даже при блокировке."""
        if isinstance(event, Message):
            text = (event.text or "").strip()
            return text.startswith("/admin")
        if isinstance(event, CallbackQuery):
            return (event.data or "").startswith("admin:")
        return False
