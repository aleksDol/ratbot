"""Обработчики онбординга пользователя."""

from __future__ import annotations

import json
import secrets

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import User
from bot.keyboards.inline import (
    get_diagnoses_keyboard,
    get_gender_keyboard,
    get_goal_keyboard,
    get_main_menu_keyboard,
)
from bot.services.nutrition_service import NutritionService
from bot.services.referral_service import referral_service
from bot.utils.texts import (
    AGE_INVALID_TEXT,
    ASK_AGE_TEXT,
    ASK_DIAGNOSES_TEXT,
    ASK_GENDER_TEXT,
    ASK_GOAL_TEXT,
    ASK_HEIGHT_WEIGHT_TEXT,
    DIAGNOSIS_LABELS,
    DIAGNOSES_HINT_TEXT,
    GOAL_LABELS,
    HEIGHT_WEIGHT_INVALID_TEXT,
    ONBOARDING_START,
    PROFILE_SAVED_TEXT,
)

router = Router(name="onboarding")
nutrition_service = NutritionService()


class OnboardingStates(StatesGroup):
    """Группа состояний FSM для пошагового онбординга пользователя."""

    gender = State()
    age = State()
    height_weight = State()
    goal = State()
    diagnoses = State()
    finish = State()


def _new_referral_code() -> str:
    """Функция генерирует новый короткий реферальный код."""
    return secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:12]


def _format_profile_diagnoses(codes: list[str]) -> str:
    """Функция преобразует список кодов диагнозов в читаемую строку."""
    if not codes:
        return "ничего критичного, готовим из того, что есть"
    return ", ".join(DIAGNOSIS_LABELS.get(code, code) for code in codes)


@router.callback_query(F.data == "onboarding:start")
async def onboarding_start_callback(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик запускает шаг выбора пола после старта онбординга."""
    await state.clear()
    await callback.message.answer(ONBOARDING_START)
    await callback.message.answer(ASK_GENDER_TEXT, reply_markup=get_gender_keyboard())
    await state.set_state(OnboardingStates.gender)
    await callback.answer()


@router.callback_query(OnboardingStates.gender, F.data.startswith("gender:"))
async def onboarding_gender(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик сохраняет пол и переводит пользователя к вводу возраста."""
    gender = callback.data.split(":", maxsplit=1)[1]
    if gender not in {"male", "female"}:
        await callback.answer()
        return

    await state.update_data(gender=gender)
    await state.set_state(OnboardingStates.age)
    await callback.message.answer(ASK_AGE_TEXT)
    await callback.answer()


@router.message(OnboardingStates.age)
async def onboarding_age(message: Message, state: FSMContext) -> None:
    """Обработчик валидирует возраст и переводит к шагу ввода роста и веса."""
    raw_age = (message.text or "").strip()
    if not raw_age.isdigit():
        await message.answer(AGE_INVALID_TEXT)
        return

    age = int(raw_age)
    if age < 10 or age > 110:
        await message.answer(AGE_INVALID_TEXT)
        return

    await state.update_data(age=age)
    await state.set_state(OnboardingStates.height_weight)
    await message.answer(ASK_HEIGHT_WEIGHT_TEXT)


@router.message(OnboardingStates.height_weight)
async def onboarding_height_weight(message: Message, state: FSMContext) -> None:
    """Обработчик валидирует рост и вес, затем переводит к выбору цели."""
    text = (message.text or "").replace(",", " ")
    parts = [part for part in text.split() if part]
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        await message.answer(HEIGHT_WEIGHT_INVALID_TEXT)
        return

    height, weight = map(int, parts)
    if not (100 <= height <= 250 and 30 <= weight <= 300):
        await message.answer(HEIGHT_WEIGHT_INVALID_TEXT)
        return

    await state.update_data(height=height, weight=weight)
    await state.set_state(OnboardingStates.goal)
    await message.answer(ASK_GOAL_TEXT, reply_markup=get_goal_keyboard())


@router.callback_query(OnboardingStates.goal, F.data.startswith("goal:"))
async def onboarding_goal(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик сохраняет цель и переводит к выбору диагнозов."""
    goal = callback.data.split(":", maxsplit=1)[1]
    if goal not in {"lose", "gain", "maintain", "tasty"}:
        await callback.answer()
        return

    await state.update_data(goal=goal, diagnoses=[])
    await state.set_state(OnboardingStates.diagnoses)
    await callback.message.answer(ASK_DIAGNOSES_TEXT, reply_markup=get_diagnoses_keyboard(set()))
    await callback.message.answer(DIAGNOSES_HINT_TEXT)
    await callback.answer()


@router.callback_query(OnboardingStates.diagnoses, F.data.startswith("diagnosis:"))
async def onboarding_diagnoses(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик управляет множественным выбором диагнозов и завершением онбординга."""
    action = callback.data.split(":", maxsplit=1)[1]
    state_data = await state.get_data()
    selected = set(state_data.get("diagnoses", []))

    if action == "none":
        selected.clear()
        await state.update_data(diagnoses=[])
        await callback.answer("🐀 Принял, ограничений не отмечаем. Не благодари.")
        await _finish_onboarding(callback.message, state)
        return

    if action == "done":
        await state.update_data(diagnoses=sorted(selected))
        await callback.answer("🐀 Закрыл список, человек.")
        await _finish_onboarding(callback.message, state)
        return

    if action not in DIAGNOSIS_LABELS:
        await callback.answer()
        return

    if action in selected:
        selected.remove(action)
    else:
        selected.add(action)

    await state.update_data(diagnoses=sorted(selected))
    await callback.message.edit_reply_markup(reply_markup=get_diagnoses_keyboard(selected))
    await callback.answer("🐀 Отметил. Я не устану, я же крыс.")


async def _finish_onboarding(message: Message, state: FSMContext) -> None:
    """Функция завершает онбординг, сохраняет профиль и показывает главное меню."""
    await state.set_state(OnboardingStates.finish)
    data = await state.get_data()

    gender = data["gender"]
    age = data["age"]
    height = data["height"]
    weight = data["weight"]
    goal = data["goal"]
    diagnoses = data.get("diagnoses", [])

    bmr = nutrition_service.calculate_bmr(weight=weight, height=height, age=age, gender=gender)
    daily_calories = nutrition_service.calculate_daily_calories(bmr=bmr, goal=goal)

    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.telegram_id == message.chat.id))
        if user is None:
            await state.clear()
            await message.answer("🐀 Я тебя потерял в базе, двуногий. Жми /start и погнали заново.")
            return

        user.gender = gender
        user.age = age
        user.height = height
        user.weight = weight
        user.goal = goal
        user.diagnoses = json.dumps(diagnoses, ensure_ascii=False)
        user.bmr = round(bmr, 2)
        user.daily_calories = daily_calories
        user.onboarding_completed = True
        if not user.referral_code:
            user.referral_code = _new_referral_code()

        await referral_service.ensure_referral_code(user, session)
        await referral_service.process_referral_after_onboarding(referred_user=user, session=session, bot=message.bot)
        await session.commit()

    profile_text = PROFILE_SAVED_TEXT.format(
        gender_icon="👨" if gender == "male" else "👩",
        gender_text="Мужчина" if gender == "male" else "Женщина",
        age=age,
        height=height,
        weight=weight,
        goal=GOAL_LABELS.get(goal, goal),
        diagnoses=_format_profile_diagnoses(diagnoses),
        bmr=int(round(bmr)),
        daily_calories=daily_calories,
    )

    await message.answer(profile_text, reply_markup=get_main_menu_keyboard())
    await state.clear()
