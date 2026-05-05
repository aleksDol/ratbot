"""Обработчики админ-панели."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from bot.database.engine import SessionLocal
from bot.database.models import User
from bot.keyboards.inline import (
    get_admin_broadcast_confirm_keyboard,
    get_admin_broadcast_diagnosis_keyboard,
    get_admin_broadcast_menu_keyboard,
    get_admin_dashboard_keyboard,
    get_admin_generations_keyboard,
    get_admin_menu_keyboard,
    get_admin_premium_keyboard,
    get_admin_settings_keyboard,
    get_admin_settings_reset_confirm_keyboard,
    get_admin_settings_stop_words_keyboard,
    get_admin_settings_trial_keyboard,
    get_admin_referrals_keyboard,
    get_admin_user_card_keyboard,
    get_admin_users_filter_keyboard,
    get_admin_users_list_keyboard,
    get_main_menu_keyboard,
)
from bot.services.admin_service import (
    get_broadcast_recipients,
    get_dashboard_metrics,
    get_expiring_premium,
    get_failed_generations,
    get_generation_chart,
    get_generation_stats,
    get_last_generations,
    get_last_payments,
    get_last_referral_pairs,
    get_premium_stats,
    get_premium_users,
    get_referral_stats,
    get_top_referrers,
    get_user_details,
    get_users_list,
    is_admin,
    log_admin_action,
    render_broadcast_text,
    search_user,
    toggle_user_block,
)
from bot.services.settings_service import DEFAULT_SETTINGS, get_int_setting, get_json_setting, get_setting, set_setting
from bot.utils.texts import (
    ADMIN_ACCESS_DENIED_TEXT,
    ADMIN_BROADCAST_CANCEL_TEXT,
    ADMIN_BROADCAST_DONE_TEXT,
    ADMIN_BROADCAST_EMPTY_SEGMENT_TEXT,
    ADMIN_BROADCAST_MENU_TEXT,
    ADMIN_BROADCAST_PREVIEW_TEXT,
    ADMIN_BROADCAST_SEGMENT_SELECTED_TEXT,
    ADMIN_BROADCAST_TEXT_EMPTY,
    ADMIN_BROADCAST_TEXT_TOO_LONG,
    ADMIN_DASHBOARD_TEXT,
    ADMIN_GENERATION_ERRORS_EMPTY_TEXT,
    ADMIN_GENERATION_ERRORS_TEXT,
    ADMIN_GENERATION_LAST_EMPTY_TEXT,
    ADMIN_GENERATION_LAST_TEXT,
    ADMIN_GENERATION_SECTION_TEXT,
    ADMIN_GENERATION_STATS_TEXT,
    ADMIN_MENU_TEXT,
    ADMIN_PREMIUM_EMPTY_TEXT,
    ADMIN_PREMIUM_EXPIRING_EMPTY_TEXT,
    ADMIN_PREMIUM_EXPIRING_TEXT,
    ADMIN_PREMIUM_PAYMENTS_EMPTY_TEXT,
    ADMIN_PREMIUM_PAYMENTS_TEXT,
    ADMIN_PREMIUM_SECTION_TEXT,
    ADMIN_PREMIUM_STATS_TEXT,
    ADMIN_REFERRAL_PAIRS_EMPTY_TEXT,
    ADMIN_REFERRAL_PAIRS_TEXT,
    ADMIN_REFERRAL_SECTION_TEXT,
    ADMIN_REFERRAL_STATS_TEXT,
    ADMIN_REFERRAL_TOP_EMPTY_TEXT,
    ADMIN_REFERRAL_TOP_TEXT,
    ADMIN_SEND_MESSAGE_PROMPT_TEXT,
    ADMIN_SEND_MESSAGE_SUCCESS_TEXT,
    ADMIN_USER_NOT_FOUND_TEXT,
    ADMIN_USER_SEARCH_PROMPT_TEXT,
    ADMIN_USERS_EMPTY_TEXT,
    ADMIN_USERS_LIST_TEXT,
    ADMIN_USERS_SECTION_TEXT,
    ADMIN_USERS_SOON_TEXT,
    ADMIN_SETTINGS_ASK_STOP_WORD_ADD,
    ADMIN_SETTINGS_ASK_STOP_WORD_REMOVE,
    ADMIN_SETTINGS_ENTER_VALUE_TEXT,
    ADMIN_SETTINGS_INVALID_TEXT,
    ADMIN_SETTINGS_RESET_CONFIRM,
    ADMIN_SETTINGS_RESET_DONE,
    ADMIN_SETTINGS_STOP_WORDS_ADDED,
    ADMIN_SETTINGS_STOP_WORDS_BAD_INDEX,
    ADMIN_SETTINGS_STOP_WORDS_EMPTY,
    ADMIN_SETTINGS_STOP_WORDS_EXISTS,
    ADMIN_SETTINGS_STOP_WORDS_REMOVED,
    ADMIN_SETTINGS_STOP_WORDS_TEXT,
    ADMIN_SETTINGS_TITLE_TEXT,
    ADMIN_SETTINGS_TRIAL_MENU_TEXT,
    ADMIN_SETTINGS_UPDATED_TEXT,
    ADMIN_SETTINGS_WELCOME_CURRENT,
    ADMIN_SETTINGS_WELCOME_UPDATED,
    BLOCKED_USER_TEXT,
    MAIN_MENU_TEXT,
    START_TEXT,
)

router = Router(name="admin")


class AdminSearchState(StatesGroup):
    """Состояния поиска пользователя в админке."""

    waiting_user_query = State()


class AdminMessageState(StatesGroup):
    """Состояния отправки сообщения пользователю из админки."""

    waiting_message_text = State()


class AdminBroadcastState(StatesGroup):
    """Состояния создания и подтверждения админ-рассылки."""

    waiting_text = State()


class AdminSettingsState(StatesGroup):
    """Состояния редактирования настроек админки."""

    waiting_value = State()
    waiting_stop_word_add = State()
    waiting_stop_word_remove = State()
    waiting_welcome_text = State()


SETTINGS_LIMITS: dict[str, tuple[int, int]] = {
    "free_monthly_limit": (1, 100),
    "referral_bonus_first": (1, 100),
    "referral_bonus_after_fifth": (1, 100),
    "premium_monthly_price": (1, 50000),
    "premium_trial_price": (1, 1000),
    "premium_trial_days": (1, 30),
}


def _format_user_card(user: User, generation_count: int, referrer: User | None) -> str:
    """Функция форматирует карточку пользователя для админки."""
    diagnoses = user.diagnoses or "[]"
    try:
        diag_list = json.loads(diagnoses)
        if isinstance(diag_list, list):
            diagnoses = ", ".join(diag_list) if diag_list else "-"
    except Exception:
        pass

    premium_until = user.premium_until.strftime("%d.%m.%Y %H:%M") if user.premium_until else "-"
    username = f"@{user.username}" if user.username else "-"
    first_name = user.first_name or ""
    last_name = user.last_name or ""
    referrer_text = f"@{referrer.username}" if referrer and referrer.username else (str(user.referrer_id) if user.referrer_id else "-")

    status = "Premium" if user.is_premium else "Free"
    blocked = "да" if user.is_blocked else "нет"
    created = user.created_at.strftime("%d.%m.%Y %H:%M") if user.created_at else "-"

    return (
        "👤 Пользователь\n\n"
        f"ID: {user.telegram_id}\n"
        f"Username: {username}\n"
        f"Имя: {first_name} {last_name}\n\n"
        f"📅 Регистрация: {created}\n"
        f"👤 Профиль: {user.gender or '-'}, {user.age or '-'} лет, {user.height or '-'} см, {user.weight or '-'} кг\n"
        f"🎯 Цель: {user.goal or '-'}\n"
        f"🩺 Диагнозы: {diagnoses}\n\n"
        f"💳 Статус: {status}\n"
        f"Premium до: {premium_until}\n\n"
        f"🍳 Генераций всего: {generation_count}\n"
        f"🍳 Базовых использовано: {user.used_recipes}/{user.base_recipes}\n"
        f"🎁 Бонусных рецептов: {user.bonus_recipes}\n\n"
        f"👥 Пригласил: {user.referral_count}\n"
        f"🔗 Приглашён: {referrer_text}\n"
        f"🚫 Заблокирован: {blocked}"
    )


def _segment_human_name(segment: str, diagnosis: str | None = None) -> str:
    """Функция возвращает человекочитаемое название сегмента рассылки."""
    mapping = {
        "all": "Всем пользователям",
        "free": "Бесплатным",
        "premium": "Premium",
        "inactive_7": "Неактивным 7+ дней",
        "diagnosis": f"По диагнозу: {diagnosis or '-'}",
    }
    return mapping.get(segment, segment)


async def _settings_snapshot(session) -> dict:
    """Функция собирает срез текущих настроек для экрана админки."""
    free_monthly_limit = await get_int_setting(session, "free_monthly_limit", 5)
    referral_bonus_first = await get_int_setting(session, "referral_bonus_first", 3)
    referral_bonus_after_fifth = await get_int_setting(session, "referral_bonus_after_fifth", 5)
    premium_monthly_price = await get_int_setting(session, "premium_monthly_price", 790)
    premium_trial_price = await get_int_setting(session, "premium_trial_price", 1)
    premium_trial_days = await get_int_setting(session, "premium_trial_days", 3)
    stop_words = await get_json_setting(session, "medical_stop_words", [])
    return {
        "free_monthly_limit": free_monthly_limit,
        "referral_bonus_first": referral_bonus_first,
        "referral_bonus_after_fifth": referral_bonus_after_fifth,
        "premium_monthly_price": premium_monthly_price,
        "premium_trial_price": premium_trial_price,
        "premium_trial_days": premium_trial_days,
        "stop_words_count": len(stop_words),
    }


def _format_stop_words(items: list[str]) -> str:
    """Функция форматирует список стоп-слов для удобного чтения."""
    if not items:
        return ADMIN_SETTINGS_STOP_WORDS_EMPTY
    return ADMIN_SETTINGS_STOP_WORDS_TEXT.format(items="\n".join(f"{idx}. {word}" for idx, word in enumerate(items, start=1)))


@router.message(Command("admin"))
async def admin_open(message: Message) -> None:
    """Обработчик команды /admin открывает админку для авторизованных администраторов."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    async with SessionLocal() as session:
        await log_admin_action(session=session, admin_id=message.from_user.id, action="admin_open")
        await session.commit()

    await message.answer(ADMIN_MENU_TEXT, reply_markup=get_admin_menu_keyboard())


@router.callback_query(F.data == "admin:menu")
async def admin_menu(callback: CallbackQuery) -> None:
    """Обработчик отображает главное меню админки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await callback.message.answer(ADMIN_MENU_TEXT, reply_markup=get_admin_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data.in_({"admin:dashboard", "admin:dashboard_refresh"}))
async def admin_dashboard(callback: CallbackQuery) -> None:
    """Обработчик показывает дашборд админ-метрик."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        await log_admin_action(session=session, admin_id=callback.from_user.id, action="admin_dashboard_open")
        metrics = await get_dashboard_metrics(session=session)
        await session.commit()

    await callback.message.answer(ADMIN_DASHBOARD_TEXT.format(**metrics), reply_markup=get_admin_dashboard_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:users")
async def admin_users_section(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел пользователей админки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        await log_admin_action(session, callback.from_user.id, "admin_users_open")
        await session.commit()

    await callback.message.answer(ADMIN_USERS_SECTION_TEXT, reply_markup=get_admin_users_filter_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("admin:users:"))
async def admin_users_list(callback: CallbackQuery) -> None:
    """Обработчик показывает список пользователей с фильтрами и пагинацией."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    _, _, filter_name, page_raw = (callback.data or "").split(":")
    page = int(page_raw)

    async with SessionLocal() as session:
        users, total = await get_users_list(session=session, filter_name=filter_name, page=page, per_page=10)

    if total == 0:
        await callback.message.answer(ADMIN_USERS_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for idx, user in enumerate(users, start=1):
        name = f"@{user['username']}" if user["username"] else (user["first_name"] or str(user["telegram_id"]))
        lines.append(f"{idx}. {name} | {user['status']} | refs: {user['referral_count']} | gen: {user['generation_count']}")

    await callback.message.answer(
        ADMIN_USERS_LIST_TEXT.format(page=page + 1, items="\n".join(lines)),
        reply_markup=get_admin_users_list_keyboard(users=users, filter_name=filter_name, page=page, total=total, per_page=10),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:users_search")
async def admin_user_search_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик переводит админа в режим поиска пользователя."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await state.set_state(AdminSearchState.waiting_user_query)
    await callback.message.answer(ADMIN_USER_SEARCH_PROMPT_TEXT)
    await callback.answer()


@router.message(AdminSearchState.waiting_user_query)
async def admin_user_search_handle(message: Message, state: FSMContext) -> None:
    """Обработчик выполняет поиск пользователя по username или telegram_id."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    query = (message.text or "").strip()
    async with SessionLocal() as session:
        await log_admin_action(session, message.from_user.id, "admin_user_search", {"query": query})
        user = await search_user(session, query)
        await session.commit()

    if user is None:
        await message.answer(ADMIN_USER_NOT_FOUND_TEXT)
        return

    await state.clear()
    async with SessionLocal() as session:
        details = await get_user_details(session, user.telegram_id)

    if not details:
        await message.answer(ADMIN_USER_NOT_FOUND_TEXT)
        return

    await message.answer(
        _format_user_card(details["user"], details["generation_count"], details["referrer"]),
        reply_markup=get_admin_user_card_keyboard(details["user"].telegram_id, "all", 0, details["user"].is_blocked),
    )


@router.callback_query(F.data.startswith("admin:user_view:"))
async def admin_user_view(callback: CallbackQuery) -> None:
    """Обработчик показывает карточку пользователя из списка."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    _, _, user_id_raw, back_filter, page_raw = (callback.data or "").split(":")
    user_id = int(user_id_raw)
    page = int(page_raw)

    async with SessionLocal() as session:
        await log_admin_action(session, callback.from_user.id, "admin_user_view", {"user_id": user_id})
        details = await get_user_details(session, user_id)
        await session.commit()

    if details is None:
        await callback.message.answer(ADMIN_USER_NOT_FOUND_TEXT)
        await callback.answer()
        return

    await callback.message.answer(
        _format_user_card(details["user"], details["generation_count"], details["referrer"]),
        reply_markup=get_admin_user_card_keyboard(user_id, back_filter, page, details["user"].is_blocked),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:user_msg:"))
async def admin_user_message_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик запускает режим отправки сообщения выбранному пользователю."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    user_id = int((callback.data or "").split(":")[2])
    await state.set_state(AdminMessageState.waiting_message_text)
    await state.update_data(target_user_id=user_id)
    await callback.message.answer(ADMIN_SEND_MESSAGE_PROMPT_TEXT)
    await callback.answer()


@router.message(AdminMessageState.waiting_message_text)
async def admin_user_message_send(message: Message, state: FSMContext) -> None:
    """Обработчик отправляет админское сообщение выбранному пользователю."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    text = (message.text or "").strip()
    if not target_user_id or not text:
        await message.answer(ADMIN_USER_NOT_FOUND_TEXT)
        return

    await message.bot.send_message(chat_id=target_user_id, text=text)

    async with SessionLocal() as session:
        await log_admin_action(
            session,
            message.from_user.id,
            "admin_send_user_message",
            {"target_user_id": target_user_id, "text": text[:300]},
        )
        await session.commit()

    await state.clear()
    await message.answer(ADMIN_SEND_MESSAGE_SUCCESS_TEXT)


@router.callback_query(F.data.startswith("admin:user_block:"))
async def admin_user_toggle_block(callback: CallbackQuery) -> None:
    """Обработчик переключает блокировку пользователя."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    _, _, user_id_raw, back_filter, page_raw = (callback.data or "").split(":")
    user_id = int(user_id_raw)
    page = int(page_raw)

    async with SessionLocal() as session:
        user = await toggle_user_block(session, user_id)
        if user is None:
            await callback.message.answer(ADMIN_USER_NOT_FOUND_TEXT)
            await callback.answer()
            return

        await log_admin_action(session, callback.from_user.id, "admin_toggle_user_block", {"user_id": user_id, "is_blocked": user.is_blocked})
        details = await get_user_details(session, user_id)
        await session.commit()

    await callback.message.answer(
        _format_user_card(details["user"], details["generation_count"], details["referrer"]),
        reply_markup=get_admin_user_card_keyboard(user_id, back_filter, page, details["user"].is_blocked),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:generations")
async def admin_generations_section(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел генераций админки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        await log_admin_action(session, callback.from_user.id, "admin_generation_open")
        stats = await get_generation_stats(session)
        await session.commit()

    await callback.message.answer(
        ADMIN_GENERATION_STATS_TEXT.format(**stats),
        reply_markup=get_admin_generations_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:gen_last")
async def admin_generations_last(callback: CallbackQuery) -> None:
    """Обработчик выводит последние успешные генерации."""
    async with SessionLocal() as session:
        items = await get_last_generations(session, 20)
        users = {u.telegram_id: u for u in (await session.scalars(select(User).where(User.telegram_id.in_([g.user_id for g in items] if items else [0])))).all()}

    if not items:
        await callback.message.answer(ADMIN_GENERATION_LAST_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for idx, g in enumerate(items, start=1):
        user = users.get(g.user_id)
        uname = f"@{user.username}" if user and user.username else str(g.user_id)
        created = g.created_at.strftime("%H:%M") if g.created_at else "--:--"
        lines.append(f"{idx}. {created} | {uname} | {g.ingredients_input[:40]} → {g.recipe_name or '-'}")

    await callback.message.answer(ADMIN_GENERATION_LAST_TEXT.format(items="\n".join(lines)))
    await callback.answer()


@router.callback_query(F.data == "admin:gen_chart")
async def admin_generations_chart(callback: CallbackQuery) -> None:
    """Обработчик выводит текстовый график генераций за 7 дней."""
    async with SessionLocal() as session:
        data = await get_generation_chart(session, days=7)

    if not data:
        await callback.message.answer("🐀 За последние дни тишина. График пока пустой.")
        await callback.answer()
        return

    lines = []
    for day, cnt in data:
        label = day.strftime("%a").upper()
        bars = "█" * max(min(cnt // 5, 20), 1)
        lines.append(f"{label}: {bars} {cnt}")

    await callback.message.answer("\n".join(lines))
    await callback.answer()


@router.callback_query(F.data == "admin:gen_errors")
async def admin_generations_errors(callback: CallbackQuery) -> None:
    """Обработчик выводит последние неуспешные генерации."""
    async with SessionLocal() as session:
        items = await get_failed_generations(session, 10)
        users = {u.telegram_id: u for u in (await session.scalars(select(User).where(User.telegram_id.in_([g.user_id for g in items] if items else [0])))).all()}

    if not items:
        await callback.message.answer(ADMIN_GENERATION_ERRORS_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for g in items:
        user = users.get(g.user_id)
        uname = f"@{user.username}" if user and user.username else str(g.user_id)
        created = g.created_at.strftime("%d.%m %H:%M") if g.created_at else "--"
        lines.append(f"{created} | {uname}\n{g.ingredients_input[:80]}\n❌ {g.error_message or '-'}")

    await callback.message.answer(ADMIN_GENERATION_ERRORS_TEXT.format(items="\n\n".join(lines)))
    await callback.answer()


@router.callback_query(F.data == "admin:referrals")
async def admin_referrals_section(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел рефералов админки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        await log_admin_action(session, callback.from_user.id, "admin_referrals_open")
        stats = await get_referral_stats(session)
        await session.commit()

    await callback.message.answer(ADMIN_REFERRAL_STATS_TEXT.format(**stats), reply_markup=get_admin_referrals_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:ref_top")
async def admin_ref_top(callback: CallbackQuery) -> None:
    """Обработчик показывает топ приглашающих пользователей."""
    async with SessionLocal() as session:
        users = await get_top_referrers(session, 20)

    if not users:
        await callback.message.answer(ADMIN_REFERRAL_TOP_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for idx, user in enumerate(users, start=1):
        uname = f"@{user.username}" if user.username else str(user.telegram_id)
        lines.append(f"{idx}. {uname} — {user.referral_count} друзей, бонусных сейчас: {user.bonus_recipes}")

    await callback.message.answer(ADMIN_REFERRAL_TOP_TEXT.format(items="\n".join(lines)))
    await callback.answer()


@router.callback_query(F.data == "admin:ref_pairs")
async def admin_ref_pairs(callback: CallbackQuery) -> None:
    """Обработчик показывает последние реферальные связки."""
    async with SessionLocal() as session:
        pairs = await get_last_referral_pairs(session, 20)
        ids = [p.referrer_id for p in pairs] + [p.referred_id for p in pairs]
        users = {u.telegram_id: u for u in (await session.scalars(select(User).where(User.telegram_id.in_(ids if ids else [0])))).all()}

    if not pairs:
        await callback.message.answer(ADMIN_REFERRAL_PAIRS_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for p in pairs:
        referrer = users.get(p.referrer_id)
        referred = users.get(p.referred_id)
        referrer_name = f"@{referrer.username}" if referrer and referrer.username else str(p.referrer_id)
        referred_name = f"@{referred.username}" if referred and referred.username else str(p.referred_id)
        date_text = p.created_at.strftime("%d.%m") if p.created_at else "--.--"
        lines.append(f"{referrer_name} → {referred_name} ({date_text})")

    await callback.message.answer(ADMIN_REFERRAL_PAIRS_TEXT.format(items="\n".join(lines)))
    await callback.answer()


@router.callback_query(F.data == "admin:premium")
async def admin_premium_section(callback: CallbackQuery) -> None:
    """Обработчик открывает раздел premium-метрик админки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        await log_admin_action(session, callback.from_user.id, "admin_premium_open")
        stats = await get_premium_stats(session)
        await session.commit()

    await callback.message.answer(ADMIN_PREMIUM_STATS_TEXT.format(**stats), reply_markup=get_admin_premium_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("admin:prem_list:"))
async def admin_premium_list(callback: CallbackQuery) -> None:
    """Обработчик показывает список пользователей с premium."""
    page = int((callback.data or "").split(":")[2])
    async with SessionLocal() as session:
        users, total = await get_premium_users(session, page=page, per_page=10)

    if total == 0:
        await callback.message.answer(ADMIN_PREMIUM_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for idx, user in enumerate(users, start=1):
        uname = f"@{user.username}" if user.username else str(user.telegram_id)
        until = user.premium_until.strftime("%d.%m.%Y") if user.premium_until else "-"
        lines.append(f"{idx}. {uname} | до {until}")

    await callback.message.answer(ADMIN_PREMIUM_SECTION_TEXT.format(page=page + 1, items="\n".join(lines)))
    await callback.answer()


@router.callback_query(F.data == "admin:prem_exp")
async def admin_premium_expiring(callback: CallbackQuery) -> None:
    """Обработчик выводит пользователей с premium, истекающим в ближайшие 7 дней."""
    async with SessionLocal() as session:
        users = await get_expiring_premium(session, days=7)

    if not users:
        await callback.message.answer(ADMIN_PREMIUM_EXPIRING_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for user in users:
        uname = f"@{user.username}" if user.username else str(user.telegram_id)
        until = user.premium_until.strftime("%d.%m.%Y") if user.premium_until else "-"
        lines.append(f"{uname} — до {until}\n/remind_{user.telegram_id}")

    await callback.message.answer(ADMIN_PREMIUM_EXPIRING_TEXT.format(items="\n\n".join(lines)))
    await callback.answer()


@router.message(F.text.regexp(r"^/remind_\d+$"))
async def admin_send_expiring_reminder(message: Message) -> None:
    """Обработчик отправляет напоминание о скором завершении premium подписки."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    target_user_id = int(message.text.replace("/remind_", ""))
    remind_text = (
        "🐀 Эй, двуногий. Premium скоро закончится.\n\n"
        "Если не продлишь, я снова буду считать твои рецепты поштучно."
    )
    await message.bot.send_message(chat_id=target_user_id, text=remind_text)

    async with SessionLocal() as session:
        await log_admin_action(session, message.from_user.id, "admin_send_expiring_reminder", {"target_user_id": target_user_id})
        await session.commit()

    await message.answer("🐀 Напоминание отправил.")


@router.callback_query(F.data == "admin:prem_pay")
async def admin_premium_payments(callback: CallbackQuery) -> None:
    """Обработчик показывает последние платежи premium."""
    async with SessionLocal() as session:
        payments = await get_last_payments(session, 20)
        users = {u.telegram_id: u for u in (await session.scalars(select(User).where(User.telegram_id.in_([p.user_id for p in payments] if payments else [0])))).all()}

    if not payments:
        await callback.message.answer(ADMIN_PREMIUM_PAYMENTS_EMPTY_TEXT)
        await callback.answer()
        return

    lines = []
    for p in payments:
        user = users.get(p.user_id)
        uname = f"@{user.username}" if user and user.username else str(p.user_id)
        created = p.created_at.strftime("%H:%M") if p.created_at else "--:--"
        lines.append(f"{created} | {uname} | {p.payment_type} | {int(p.amount)}₽ | {p.status}")

    await callback.message.answer(ADMIN_PREMIUM_PAYMENTS_TEXT.format(items="\n".join(lines)))
    await callback.answer()


@router.callback_query(F.data == "admin:mailing")
@router.callback_query(F.data == "admin:broadcast:menu")
async def admin_broadcast_menu(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик открывает меню выбора сегмента для админ-рассылки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await state.clear()
    async with SessionLocal() as session:
        await log_admin_action(session, callback.from_user.id, "admin_broadcast_open")
        await session.commit()
    await callback.message.answer(ADMIN_BROADCAST_MENU_TEXT, reply_markup=get_admin_broadcast_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("admin:broadcast:segment:"))
async def admin_broadcast_segment(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик выбирает сегмент рассылки и переводит админа к вводу текста."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    segment = (callback.data or "").split(":")[3]
    if segment == "diagnosis":
        await callback.message.answer("🩺 Выбирай диагноз для сегмента.", reply_markup=get_admin_broadcast_diagnosis_keyboard())
        await callback.answer()
        return

    async with SessionLocal() as session:
        recipients = await get_broadcast_recipients(segment=segment, session=session)
        await log_admin_action(
            session,
            callback.from_user.id,
            "admin_broadcast_segment_selected",
            {"segment": segment, "diagnosis": None, "count": len(recipients)},
        )
        await session.commit()

    if not recipients:
        await callback.message.answer(ADMIN_BROADCAST_EMPTY_SEGMENT_TEXT)
        await callback.answer()
        return

    await state.set_state(AdminBroadcastState.waiting_text)
    await state.update_data(segment=segment, diagnosis=None, recipients_count=len(recipients))
    await callback.message.answer(
        ADMIN_BROADCAST_SEGMENT_SELECTED_TEXT.format(
            segment_name=_segment_human_name(segment),
            count=len(recipients),
        )
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin:broadcast:diagnosis:"))
async def admin_broadcast_diagnosis(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик выбирает диагнозный сегмент и переводит к вводу текста."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    diagnosis = (callback.data or "").split(":")[3]
    async with SessionLocal() as session:
        recipients = await get_broadcast_recipients(segment="diagnosis", session=session, diagnosis=diagnosis)
        await log_admin_action(
            session,
            callback.from_user.id,
            "admin_broadcast_segment_selected",
            {"segment": "diagnosis", "diagnosis": diagnosis, "count": len(recipients)},
        )
        await session.commit()

    if not recipients:
        await callback.message.answer(ADMIN_BROADCAST_EMPTY_SEGMENT_TEXT)
        await callback.answer()
        return

    await state.set_state(AdminBroadcastState.waiting_text)
    await state.update_data(segment="diagnosis", diagnosis=diagnosis, recipients_count=len(recipients))
    await callback.message.answer(
        ADMIN_BROADCAST_SEGMENT_SELECTED_TEXT.format(
            segment_name=_segment_human_name("diagnosis", diagnosis=diagnosis),
            count=len(recipients),
        )
    )
    await callback.answer()


@router.message(AdminBroadcastState.waiting_text)
async def admin_broadcast_text(message: Message, state: FSMContext) -> None:
    """Обработчик принимает текст рассылки и показывает превью."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    template = (message.text or "").strip()
    if not template:
        await message.answer(ADMIN_BROADCAST_TEXT_EMPTY)
        return
    if len(template) > 3500:
        await message.answer(ADMIN_BROADCAST_TEXT_TOO_LONG)
        return

    data = await state.get_data()
    segment = data.get("segment")
    diagnosis = data.get("diagnosis")
    if not segment:
        await state.clear()
        await message.answer("🐀 Сегмент потерялся, начни рассылку заново.")
        return

    async with SessionLocal() as session:
        recipients = await get_broadcast_recipients(segment=segment, session=session, diagnosis=diagnosis)
        if not recipients:
            await message.answer(ADMIN_BROADCAST_EMPTY_SEGMENT_TEXT)
            await state.clear()
            return
        preview = await render_broadcast_text(template, recipients[0], session)
        await session.commit()

    await state.update_data(template=template, recipients_count=len(recipients))
    await message.answer(
        ADMIN_BROADCAST_PREVIEW_TEXT.format(
            segment_name=_segment_human_name(segment, diagnosis=diagnosis),
            count=len(recipients),
            preview=preview,
        ),
        reply_markup=get_admin_broadcast_confirm_keyboard(),
    )


@router.callback_query(F.data == "admin:broadcast:cancel")
async def admin_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик отменяет подготовленную рассылку."""
    await state.clear()
    await callback.message.answer(ADMIN_BROADCAST_CANCEL_TEXT, reply_markup=get_admin_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:broadcast:confirm")
async def admin_broadcast_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик подтверждает и выполняет рассылку по выбранному сегменту."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    data = await state.get_data()
    template = data.get("template")
    segment = data.get("segment")
    diagnosis = data.get("diagnosis")
    if not template or not segment:
        await callback.message.answer("🐀 Нечего отправлять. Начни рассылку заново.")
        await callback.answer()
        return

    success_count = 0
    failed_count = 0
    recipients_count = 0

    async with SessionLocal() as session:
        recipients = await get_broadcast_recipients(segment=segment, session=session, diagnosis=diagnosis)
        recipients_count = len(recipients)
        for user in recipients:
            try:
                text = await render_broadcast_text(template, user, session)
                await callback.bot.send_message(chat_id=user.telegram_id, text=text)
                success_count += 1
            except Exception:
                failed_count += 1
            await asyncio.sleep(0.07)

        await log_admin_action(
            session,
            callback.from_user.id,
            "admin_broadcast_sent",
            {
                "segment": segment,
                "diagnosis": diagnosis,
                "recipients": recipients_count,
                "success": success_count,
                "failed": failed_count,
            },
        )
        await session.commit()

    await state.clear()
    await callback.message.answer(
        ADMIN_BROADCAST_DONE_TEXT.format(success_count=success_count, failed_count=failed_count),
        reply_markup=get_admin_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:settings")
async def admin_settings_menu(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик открывает раздел системных настроек админки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    await state.clear()
    async with SessionLocal() as session:
        snapshot = await _settings_snapshot(session)
    await callback.message.answer(ADMIN_SETTINGS_TITLE_TEXT.format(**snapshot), reply_markup=get_admin_settings_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:settings:trial_menu")
async def admin_settings_trial_menu(callback: CallbackQuery) -> None:
    """Обработчик показывает подменю настройки параметров триала."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await callback.message.answer(ADMIN_SETTINGS_TRIAL_MENU_TEXT, reply_markup=get_admin_settings_trial_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("admin:settings:edit:"))
async def admin_settings_edit_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик запускает ввод нового значения числовой настройки."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    key = (callback.data or "").split(":")[3]
    if key not in SETTINGS_LIMITS:
        await callback.answer()
        return

    async with SessionLocal() as session:
        current = await get_int_setting(session, key, DEFAULT_SETTINGS.get(key, {}).get("value", 0))

    await state.set_state(AdminSettingsState.waiting_value)
    await state.update_data(setting_key=key)
    await callback.message.answer(ADMIN_SETTINGS_ENTER_VALUE_TEXT.format(current=current))
    await callback.answer()


@router.message(AdminSettingsState.waiting_value)
async def admin_settings_edit_finish(message: Message, state: FSMContext) -> None:
    """Обработчик валидирует и сохраняет новое числовое значение настройки."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    data = await state.get_data()
    key = data.get("setting_key")
    if key not in SETTINGS_LIMITS:
        await state.clear()
        return

    try:
        value = int((message.text or "").strip())
    except ValueError:
        min_value, max_value = SETTINGS_LIMITS[key]
        await message.answer(ADMIN_SETTINGS_INVALID_TEXT.format(min_value=min_value, max_value=max_value))
        return

    min_value, max_value = SETTINGS_LIMITS[key]
    if value < min_value or value > max_value:
        await message.answer(ADMIN_SETTINGS_INVALID_TEXT.format(min_value=min_value, max_value=max_value))
        return

    async with SessionLocal() as session:
        old_value = await get_int_setting(session, key, DEFAULT_SETTINGS.get(key, {}).get("value", 0))
        await set_setting(session, key, value, "int")
        await log_admin_action(
            session,
            message.from_user.id,
            "admin_setting_changed",
            {"key": key, "old": old_value, "new": value},
        )
        await session.commit()
        snapshot = await _settings_snapshot(session)

    await state.clear()
    await message.answer(ADMIN_SETTINGS_UPDATED_TEXT.format(old=old_value, new=value))
    await message.answer(ADMIN_SETTINGS_TITLE_TEXT.format(**snapshot), reply_markup=get_admin_settings_keyboard())


@router.callback_query(F.data == "admin:settings:stop_words")
async def admin_settings_stop_words(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик показывает текущий список стоп-слов и кнопки управления."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await state.clear()
    async with SessionLocal() as session:
        words = await get_json_setting(session, "medical_stop_words", [])
    await callback.message.answer(_format_stop_words(words), reply_markup=get_admin_settings_stop_words_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:settings:stop_add")
async def admin_settings_stop_add_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик переводит админа в режим добавления стоп-слова."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await state.set_state(AdminSettingsState.waiting_stop_word_add)
    await callback.message.answer(ADMIN_SETTINGS_ASK_STOP_WORD_ADD)
    await callback.answer()


@router.message(AdminSettingsState.waiting_stop_word_add)
async def admin_settings_stop_add_finish(message: Message, state: FSMContext) -> None:
    """Обработчик добавляет новое слово в список стоп-слов."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return
    word = (message.text or "").strip().lower()
    if not word:
        await message.answer(ADMIN_SETTINGS_ASK_STOP_WORD_ADD)
        return

    async with SessionLocal() as session:
        words = await get_json_setting(session, "medical_stop_words", [])
        if word in words:
            await message.answer(ADMIN_SETTINGS_STOP_WORDS_EXISTS)
            return
        words.append(word)
        await set_setting(session, "medical_stop_words", words, "json")
        await log_admin_action(session, message.from_user.id, "admin_setting_changed", {"key": "medical_stop_words", "action": "add", "word": word})
        await session.commit()

    await state.clear()
    await message.answer(ADMIN_SETTINGS_STOP_WORDS_ADDED.format(word=word))
    await message.answer(_format_stop_words(words), reply_markup=get_admin_settings_stop_words_keyboard())


@router.callback_query(F.data == "admin:settings:stop_remove")
async def admin_settings_stop_remove_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик переводит админа в режим удаления слова из стоп-листа."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await state.set_state(AdminSettingsState.waiting_stop_word_remove)
    await callback.message.answer(ADMIN_SETTINGS_ASK_STOP_WORD_REMOVE)
    await callback.answer()


@router.message(AdminSettingsState.waiting_stop_word_remove)
async def admin_settings_stop_remove_finish(message: Message, state: FSMContext) -> None:
    """Обработчик удаляет выбранный пункт из списка стоп-слов."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    try:
        index = int((message.text or "").strip())
    except ValueError:
        await message.answer(ADMIN_SETTINGS_STOP_WORDS_BAD_INDEX)
        return

    async with SessionLocal() as session:
        words = await get_json_setting(session, "medical_stop_words", [])
        if index < 1 or index > len(words):
            await message.answer(ADMIN_SETTINGS_STOP_WORDS_BAD_INDEX)
            return
        removed = words.pop(index - 1)
        await set_setting(session, "medical_stop_words", words, "json")
        await log_admin_action(session, message.from_user.id, "admin_setting_changed", {"key": "medical_stop_words", "action": "remove", "word": removed})
        await session.commit()

    await state.clear()
    await message.answer(ADMIN_SETTINGS_STOP_WORDS_REMOVED.format(word=removed))
    await message.answer(_format_stop_words(words), reply_markup=get_admin_settings_stop_words_keyboard())


@router.callback_query(F.data == "admin:settings:welcome")
async def admin_settings_welcome_start(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик запускает изменение текста приветствия."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    async with SessionLocal() as session:
        current = await get_setting(session, "welcome_text", "")
    await state.set_state(AdminSettingsState.waiting_welcome_text)
    await callback.message.answer(ADMIN_SETTINGS_WELCOME_CURRENT.format(text=current))
    await callback.answer()


@router.message(AdminSettingsState.waiting_welcome_text)
async def admin_settings_welcome_finish(message: Message, state: FSMContext) -> None:
    """Обработчик сохраняет новый текст приветствия."""
    if not is_admin(message.from_user.id):
        await message.answer(ADMIN_ACCESS_DENIED_TEXT)
        return

    text = (message.text or "").strip()
    if not text or len(text) > 3500:
        await message.answer(ADMIN_BROADCAST_TEXT_TOO_LONG)
        return

    async with SessionLocal() as session:
        old_value = await get_setting(session, "welcome_text", "")
        await set_setting(session, "welcome_text", text, "str")
        await log_admin_action(session, message.from_user.id, "admin_setting_changed", {"key": "welcome_text", "old": old_value[:200], "new": text[:200]})
        await session.commit()
        snapshot = await _settings_snapshot(session)

    await state.clear()
    await message.answer(ADMIN_SETTINGS_WELCOME_UPDATED)
    await message.answer(ADMIN_SETTINGS_TITLE_TEXT.format(**snapshot), reply_markup=get_admin_settings_keyboard())


@router.callback_query(F.data == "admin:settings:reset_confirm")
async def admin_settings_reset_confirm(callback: CallbackQuery) -> None:
    """Обработчик запрашивает подтверждение сброса настроек к дефолту."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return
    await callback.message.answer(ADMIN_SETTINGS_RESET_CONFIRM, reply_markup=get_admin_settings_reset_confirm_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:settings:reset_apply")
async def admin_settings_reset_apply(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработчик выполняет сброс системных настроек к значениям по умолчанию."""
    if not is_admin(callback.from_user.id):
        await callback.message.answer(ADMIN_ACCESS_DENIED_TEXT)
        await callback.answer()
        return

    async with SessionLocal() as session:
        for key, setting_data in DEFAULT_SETTINGS.items():
            await set_setting(session, key, setting_data["value"], setting_data["value_type"])
        await set_setting(session, "welcome_text", START_TEXT, "str")
        await log_admin_action(session, callback.from_user.id, "admin_settings_reset")
        await session.commit()
        snapshot = await _settings_snapshot(session)

    await state.clear()
    await callback.message.answer(ADMIN_SETTINGS_RESET_DONE)
    await callback.message.answer(ADMIN_SETTINGS_TITLE_TEXT.format(**snapshot), reply_markup=get_admin_settings_keyboard())
    await callback.answer()


@router.callback_query(F.data == "admin:exit")
async def admin_exit(callback: CallbackQuery) -> None:
    """Обработчик закрывает админку и возвращает пользователя в основное меню."""
    await callback.message.answer(MAIN_MENU_TEXT, reply_markup=get_main_menu_keyboard())
    await callback.answer()
