"""Инлайн-клавиатуры бота."""

from __future__ import annotations

import math
from uuid import UUID

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot.database.models import Recipe
from bot.utils.texts import DIAGNOSIS_LABELS, START_BUTTON_TEXT


# existing functions kept

def get_start_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder(); builder.button(text=START_BUTTON_TEXT, callback_data="onboarding:start"); return builder.as_markup()

def get_gender_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="👨 Мужчина", callback_data="gender:male"); b.button(text="👩 Женщина", callback_data="gender:female"); b.adjust(2); return b.as_markup()

def get_goal_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🔥 Похудеть", callback_data="goal:lose"); b.button(text="💪 Набрать мышечную массу", callback_data="goal:gain"); b.button(text="⚖️ Поддерживать вес", callback_data="goal:maintain"); b.button(text="🍔 Просто вкусно питаться", callback_data="goal:tasty"); b.adjust(1); return b.as_markup()

def get_diagnoses_keyboard(selected: set[str]) -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder()
    for k,l in DIAGNOSIS_LABELS.items():
        p="✅ " if k in selected else ""; b.button(text=f"{p}{l.title()}", callback_data=f"diagnosis:{k}")
    b.button(text="✅ Ничего из перечисленного", callback_data="diagnosis:none"); b.button(text="✔️ Готово (завершить выбор)", callback_data="diagnosis:done"); b.adjust(1); return b.as_markup()

def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🍳 Что приготовить из продуктов?", callback_data="menu:cook"); b.button(text="📋 Мои сохранённые", callback_data="menu:favorites"); b.button(text="👥 Реферальная программа", callback_data="menu:referral"); b.button(text="⭐ Премиум-доступ", callback_data="menu:premium"); b.button(text="⚙️ Изменить данные профиля", callback_data="menu:profile"); b.adjust(1); return b.as_markup()

def get_recipe_result_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🔄 Другой рецепт", callback_data="cook:retry"); b.button(text="⭐ Сохранить", callback_data="cook:favorite"); b.button(text="🔙 В меню", callback_data="cook:menu"); b.adjust(1); return b.as_markup()

def get_limit_reached_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="👥 Пригласить друга", callback_data="menu:referral"); b.button(text="⭐ Премиум", callback_data="menu:premium"); b.button(text="🔙 В главное меню", callback_data="cook:menu"); b.adjust(1); return b.as_markup()

def get_favorites_empty_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🍳 Что приготовить из продуктов?", callback_data="menu:cook"); b.button(text="🔙 В главное меню", callback_data="cook:menu"); b.adjust(1); return b.as_markup()

def get_favorites_list_keyboard(recipes: list[Recipe], page: int, total: int, page_size: int = 5) -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder()
    for i,r in enumerate(recipes, start=1): b.button(text=str(i), callback_data=f"favorites:view:{r.id}:{page}")
    pages=max(math.ceil(total/page_size),1)
    if page>0: b.button(text="⬅️ Назад", callback_data=f"favorites:list:{page-1}")
    if page+1<pages: b.button(text="➡️ Вперёд", callback_data=f"favorites:list:{page+1}")
    b.button(text="🔙 В главное меню", callback_data="cook:menu"); b.adjust(5,2,1); return b.as_markup()

def get_favorite_view_keyboard(recipe_id: UUID, page: int) -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🗑 Удалить из избранного", callback_data=f"favorites:delete:{recipe_id}:{page}"); b.button(text="🔙 К списку", callback_data=f"favorites:back:{page}"); b.button(text="🔙 В главное меню", callback_data="cook:menu"); b.adjust(1); return b.as_markup()

def get_referral_menu_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📤 Поделиться ссылкой", callback_data="referral:share"); b.button(text="📊 Моя статистика", callback_data="referral:stats"); b.button(text="🔙 Главное меню", callback_data="referral:menu"); b.adjust(1); return b.as_markup()

def get_premium_guest_keyboard(trial_available: bool, trial_price: int = 1, premium_price: int = 790) -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder();
    if trial_available: b.button(text=f"🚀 Попробовать 3 дня за {trial_price}₽", callback_data="premium:trial")
    b.button(text=f"💳 Купить Premium за {premium_price}₽", callback_data="premium:buy"); b.button(text="🔙 В главное меню", callback_data="premium:menu"); b.adjust(1); return b.as_markup()

def get_premium_active_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📅 Меню на день (скоро)", callback_data="premium:day"); b.button(text="📆 Меню на неделю (скоро)", callback_data="premium:week"); b.button(text="🛒 Список покупок (скоро)", callback_data="premium:shopping"); b.button(text="🔙 В главное меню", callback_data="premium:menu"); b.adjust(1); return b.as_markup()

def get_premium_back_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🔙 В главное меню", callback_data="premium:menu"); b.adjust(1); return b.as_markup()

def get_admin_menu_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📊 Дашборд", callback_data="admin:dashboard"); b.button(text="👥 Пользователи", callback_data="admin:users"); b.button(text="🍳 Генерации", callback_data="admin:generations"); b.button(text="👥 Рефералы", callback_data="admin:referrals"); b.button(text="⭐ Premium", callback_data="admin:premium"); b.button(text="📨 Рассылка", callback_data="admin:mailing"); b.button(text="⚙️ Настройки", callback_data="admin:settings"); b.button(text="🔙 Выйти", callback_data="admin:exit"); b.adjust(1); return b.as_markup()

def get_admin_dashboard_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🔄 Обновить", callback_data="admin:dashboard_refresh"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_users_filter_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📋 Все пользователи", callback_data="admin:users:all:0"); b.button(text="🔍 Найти по username/ID", callback_data="admin:users_search"); b.button(text="⭐ Premium-пользователи", callback_data="admin:users:premium:0"); b.button(text="🆓 Бесплатные", callback_data="admin:users:free:0"); b.button(text="📅 За сегодня", callback_data="admin:users:today:0"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_users_list_keyboard(users: list[dict], filter_name: str, page: int, total: int, per_page: int) -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder()
    for i,u in enumerate(users, start=1): b.button(text=str(i), callback_data=f"admin:user_view:{u['telegram_id']}:{filter_name}:{page}")
    pages=max(math.ceil(total/per_page),1)
    if page>0: b.button(text="⬅️ Назад", callback_data=f"admin:users:{filter_name}:{page-1}")
    if page+1<pages: b.button(text="➡️ Вперёд", callback_data=f"admin:users:{filter_name}:{page+1}")
    b.button(text="🔙 В раздел пользователей", callback_data="admin:users")
    b.adjust(5,2,1); return b.as_markup()

def get_admin_user_card_keyboard(user_id: int, back_filter: str, page: int, is_blocked: bool) -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📨 Написать", callback_data=f"admin:user_msg:{user_id}:{back_filter}:{page}"); b.button(text=("✅ Разблокировать" if is_blocked else "🚫 Заблокировать"), callback_data=f"admin:user_block:{user_id}:{back_filter}:{page}"); b.button(text="🔙 Назад", callback_data=f"admin:users:{back_filter}:{page}"); b.adjust(1); return b.as_markup()

def get_admin_generations_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📋 Последние 20", callback_data="admin:gen_last"); b.button(text="📊 График по дням", callback_data="admin:gen_chart"); b.button(text="❌ Последние ошибки", callback_data="admin:gen_errors"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_referrals_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🏆 Топ-20 приглашающих", callback_data="admin:ref_top"); b.button(text="📋 Последние связки", callback_data="admin:ref_pairs"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_premium_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="📋 Список Premium", callback_data="admin:prem_list:0"); b.button(text="📅 Истекают за 7 дней", callback_data="admin:prem_exp"); b.button(text="💳 Последние платежи", callback_data="admin:prem_pay"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_broadcast_menu_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="👥 Всем пользователям", callback_data="admin:broadcast:segment:all"); b.button(text="🆓 Бесплатным", callback_data="admin:broadcast:segment:free"); b.button(text="⭐ Premium", callback_data="admin:broadcast:segment:premium"); b.button(text="🩺 По диагнозу", callback_data="admin:broadcast:segment:diagnosis"); b.button(text="📅 Неактивным 7+ дней", callback_data="admin:broadcast:segment:inactive_7"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_broadcast_diagnosis_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🩸 Диабет 1 типа", callback_data="admin:broadcast:diagnosis:diabetes_1"); b.button(text="🩸 Диабет 2 типа", callback_data="admin:broadcast:diagnosis:diabetes_2"); b.button(text="🫀 Гипертония", callback_data="admin:broadcast:diagnosis:hypertension"); b.button(text="🍞 Целиакия", callback_data="admin:broadcast:diagnosis:celiac"); b.button(text="🥛 Лактоза", callback_data="admin:broadcast:diagnosis:lactose"); b.button(text="😤 Панкреатит", callback_data="admin:broadcast:diagnosis:pancreatitis"); b.button(text="🪨 Подагра", callback_data="admin:broadcast:diagnosis:gout"); b.button(text="🔙 Назад", callback_data="admin:broadcast:menu"); b.adjust(1); return b.as_markup()

def get_admin_broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="✅ Отправить сейчас", callback_data="admin:broadcast:confirm"); b.button(text="❌ Отмена", callback_data="admin:broadcast:cancel"); b.adjust(1); return b.as_markup()

def get_admin_settings_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="🍳 Базовый лимит", callback_data="admin:settings:edit:free_monthly_limit"); b.button(text="🎁 Бонус 1–4", callback_data="admin:settings:edit:referral_bonus_first"); b.button(text="🎁 Бонус 5+", callback_data="admin:settings:edit:referral_bonus_after_fifth"); b.button(text="💳 Цена Premium", callback_data="admin:settings:edit:premium_monthly_price"); b.button(text="🚀 Триал", callback_data="admin:settings:trial_menu"); b.button(text="🚫 Стоп-слова", callback_data="admin:settings:stop_words"); b.button(text="📝 Текст приветствия", callback_data="admin:settings:welcome"); b.button(text="🔄 Сбросить в дефолт", callback_data="admin:settings:reset_confirm"); b.button(text="🔙 Назад", callback_data="admin:menu"); b.adjust(1); return b.as_markup()

def get_admin_settings_trial_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="💰 Цена триала", callback_data="admin:settings:edit:premium_trial_price"); b.button(text="⏳ Дней триала", callback_data="admin:settings:edit:premium_trial_days"); b.button(text="🔙 Назад", callback_data="admin:settings"); b.adjust(1); return b.as_markup()

def get_admin_settings_stop_words_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="➕ Добавить слово", callback_data="admin:settings:stop_add"); b.button(text="➖ Удалить слово", callback_data="admin:settings:stop_remove"); b.button(text="🔙 Назад", callback_data="admin:settings"); b.adjust(1); return b.as_markup()

def get_admin_settings_reset_confirm_keyboard() -> InlineKeyboardMarkup:
    b=InlineKeyboardBuilder(); b.button(text="✅ Да, сбросить", callback_data="admin:settings:reset_apply"); b.button(text="❌ Нет", callback_data="admin:settings"); b.adjust(1); return b.as_markup()
