"""Стартовые обработчики бота."""

from aiogram import Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import Message
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import User
from bot.keyboards.inline import get_main_menu_keyboard, get_start_keyboard
from bot.services.referral_service import referral_service
from bot.services.settings_service import get_setting
from bot.utils.texts import MAIN_MENU_TEXT, START_TEXT

router = Router(name="start")


def _parse_referral_code(command: CommandObject | None) -> str | None:
    """Функция извлекает referral_code из deep-link аргумента /start."""
    if not command or not command.args:
        return None

    arg = command.args.strip()
    if arg.startswith("ref_"):
        code = arg.replace("ref_", "", 1).strip()
        if code:
            return code
    return None


async def _get_or_create_user(message: Message, referral_code: str | None) -> User:
    """Функция получает пользователя или создаёт нового с безопасной обработкой реферера."""
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == message.from_user.id))

        if user is None:
            user = User(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                first_name=message.from_user.first_name,
                last_name=message.from_user.last_name,
                referral_code="",
            )
            session.add(user)
            await session.flush()
            await referral_service.ensure_referral_code(user, session)

        if not user.referral_code:
            await referral_service.ensure_referral_code(user, session)

        if referral_code and not user.referrer_id:
            referrer_id = await referral_service.resolve_referrer_id_by_code(
                referral_code=referral_code,
                current_user_id=user.telegram_id,
                session=session,
            )
            if referrer_id is not None:
                user.referrer_id = referrer_id

        await session.commit()
        await session.refresh(user)
        return user


@router.message(CommandStart())
async def start_command(message: Message, command: CommandObject) -> None:
    """Обработчик приветствует пользователя и отправляет нужный сценарий входа."""
    referral_code = _parse_referral_code(command)
    user = await _get_or_create_user(message, referral_code)
    async with SessionLocal() as session:
        welcome_text = await get_setting(session, "welcome_text", START_TEXT)

    if user.onboarding_completed:
        await message.answer(MAIN_MENU_TEXT, reply_markup=get_main_menu_keyboard())
        return

    await message.answer(welcome_text, reply_markup=get_start_keyboard())
