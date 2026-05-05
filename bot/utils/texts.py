"""Тексты бота в фирменном стиле дерзкого крыса-повара."""

START_TEXT = """
🐀 Привет, двуногий! Меня зовут Шеф-Рат.

Я — тот самый грызун, который знает, что у тебя в холодильнике бардак, но из этого можно сделать конфетку.

🍳 Что я умею:
• Подбирать блюда из твоих продуктов (даже если там только кетчуп и лук)
• Давать пошаговые рецепты, с которыми справится даже голубь
• Считать калории и КБЖУ под твою цель
• Учитывать хронические заболевания (диабет, гипертония, панкреатит и другие)

⚠️ Важно: Я не врач, я крыс-повар. Мои рекомендации — общие принципы диетологии. Перед резкой сменой питания проконсультируйся со специалистом, человек.

Давай познакомимся поближе. Я задам пару вопросов, чтобы не навредить.
"""

ONBOARDING_START = "🐀 Поехали! Сейчас узнаю о тебе всё, что нужно."
START_BUTTON_TEXT = "🍳 Давай знакомиться"

ASK_GENDER_TEXT = "🐀 Выбирай пол, человек. Без этого я КБЖУ считаю, как крыс в тумане."
ASK_AGE_TEXT = "🐀 Сколько тебе полных лет? Напиши просто цифру, например: 28. От этого зависит твой метаболизм."
AGE_INVALID_TEXT = "🐀 Эй, двуногий, ты издеваешься? Напиши реальный возраст. От 10 до 110."
ASK_HEIGHT_WEIGHT_TEXT = "🐀 Теперь рост и вес. Через пробел, в сантиметрах и килограммах. Например: 175 80"
HEIGHT_WEIGHT_INVALID_TEXT = "🐀 Что-то не так. Напиши рост и вес через пробел: сначала рост (см), потом вес (кг). Например: 175 80"
ASK_GOAL_TEXT = "🐀 Какую цель преследуем? Честно, я не осужу."
ASK_DIAGNOSES_TEXT = (
    "🐀 Теперь серьёзный вопрос. Есть хронические заболевания, которые влияют на питание? "
    "Выбери всё, что относится. Если нет — жми 'Ничего из перечисленного'."
)
DIAGNOSES_HINT_TEXT = "🐀 Ткни диагнозы и жми 'Готово'. Крысы выживают стаями, я тебя не брошу."

COOK_ASK_INGREDIENTS_TEXT = "🐀 Пиши всё, что у тебя есть. Можно списком. Я разберусь, двуногий."
COOK_GENERATING_TEXT = "🐀 Ща, двуногий… собираю тебе что-то нормальное."
COOK_REMAINING_TEXT = "Осталось базовых рецептов: {base_left}/{base_total}\nБонусных рецептов: {bonus_left}"
COOK_POST_TEXT = "🐀 Если не зашло — жми «другой рецепт». Я тебе ещё накидаю."
COOK_ERROR_TEXT = "🐀 Что-то пошло не так на моей кухне. Дай мне секунду... Попробуй ещё раз."
COOK_TIMEOUT_TEXT = "🐀 Сегодня кухня бастует. Попробуй позже."
COOK_RATE_LIMIT_TEXT = "🐀 Не торопись, двуногий. Я не успеваю готовить так быстро."
COOK_LIMIT_TEXT = (
    "🐀 Всё, двуногий. Бесплатные рецепты на этот месяц ты уже схрумкал.\n\n"
    "Но я не жадный грызун:\n\n"
    "👥 Позови друга — получишь бонусные рецепты.\n"
    "⭐ Или бери Premium, и я буду кормить тебя без ограничений."
)
COOK_BASE_CONSUMED_TEXT = "🐀 Списал 1 базовый рецепт. Не благодари."
COOK_BONUS_CONSUMED_TEXT = "🐀 Списал 1 бонусный рецепт. Крысы выживают стаями."
COOK_PREMIUM_CONSUMED_TEXT = "🐀 Premium активен. Готовь хоть весь день, я не устану, я же крыс."
FAVORITE_SAVED_TEXT = "🐀 Спрятал рецепт в избранное. Потом достанем, когда снова будет лень думать."
FAVORITE_EXISTS_TEXT = "🐀 Этот шедевр уже лежит у тебя в норе, двуногий."
FAVORITE_NOT_FOUND_TEXT = "🐀 Не нашёл, что сохранять. Сначала сгенерируй шедевр, человек."
FAVORITES_EMPTY_TEXT = "🐀 В избранном пусто. Ты ещё ни одного шедевра не спрятал."
FAVORITES_LIST_TITLE = "📋 Твои сохранённые шедевры:\n\n{items}\n\nВыбирай, что достать из норы."
FAVORITES_RECIPE_FOOTER = "🐀 Вот он, твой сохранённый шедевр. Не благодари."
FAVORITES_DELETED_TEXT = "🐀 Выкинул из избранного. Бывает, даже крысы ошибаются."
FAVORITES_NOT_FOUND_TEXT = "🐀 Этот рецепт я в норе не нашёл. Проверь список ещё раз."

REFERRAL_OVERVIEW_TEXT = (
    "🐀 Крысы выживают стаями. Приводи друга — получите плюшки.\n\n"
    "Твой друг получит: +{referred_bonus} бонусных рецепта на старте.\n\n"
    "Ты получишь:\n"
    "• +{referral_bonus_first} бонусных рецепта за каждого из первых 4 друзей.\n"
    "• +{referral_bonus_after_fifth} бонусных рецептов за 5-го и каждого следующего.\n\n"
    "Бонусные рецепты не сгорают. Лежат, ждут своего часа.\n\n"
    "Твоя ссылка:\n{referral_link}\n\n"
    "📊 Твоя статистика:\n"
    "👥 Приглашено: {referral_count}\n"
    "🎁 Бонусных рецептов сейчас: {bonus_recipes}\n"
    "🍳 Доступно всего: {total_left}"
)

REFERRAL_SHARE_TEXT = (
    "🐀 Держи ссылку, двуногий. Кидай друзьям:\n\n"
    "{referral_link}\n\n"
    "Текст для сообщения другу:\n"
    "«Я нашёл бота, который подбирает рецепты из продуктов и считает КБЖУ. "
    "По моей ссылке тебе дадут +3 рецепта: {referral_link}»"
)

REFERRAL_NOTIFY_EARLY = (
    "🐀 Эй, твой двуногий друг закончил знакомство.\n\n"
    "Ты получил +3 бонусных рецепта.\n"
    "Крысы выживают стаями."
)

REFERRAL_NOTIFY_FIFTH = (
    "🐀 Ого, это уже 5-й друг!\n\n"
    "Теперь за каждого нового двуногого я буду давать тебе +5 рецептов.\n"
    "Держи +5, заслужил."
)

REFERRAL_NOTIFY_LATE = (
    "🐀 Ещё один в крысиной стае.\n\n"
    "Ты получил +5 бонусных рецептов.\n"
    "Не благодари."
)

PREMIUM_GUEST_TEXT = (
    "🐀 Premium — это когда я из кухонного крыса превращаюсь в твоего личного шефа-диетолога.\n\n"
    "Что ты получаешь:\n\n"
    "🔥 Безлимит рецептов\n"
    "🩺 Автозамену опасных продуктов под твои ограничения\n"
    "🎯 Подбор блюд под цель: похудеть, набрать, удержать вес\n"
    "📅 Меню на день и неделю\n"
    "🛒 Список покупок\n"
    "💰 Контроль бюджета\n"
    "📊 Подробное КБЖУ\n\n"
    "Бесплатно у тебя {free_monthly_limit} рецептов в месяц.\n"
    "В Premium — готовь хоть каждый день, двуногий.\n\n"
    "Цена:\n"
    "🚀 {premium_trial_days} дня за {premium_trial_price}₽\n"
    "💳 {premium_monthly_price}₽ / месяц"
)

PREMIUM_ACTIVE_TEXT = (
    "⭐ Premium активен\n\n"
    "🐀 Ты уже в крысином люксе, человек.\n\n"
    "Доступно:\n"
    "🔥 Безлимит рецептов\n"
    "🩺 Персональная адаптация\n"
    "📅 Меню на день/неделю\n"
    "🛒 Список покупок\n\n"
    "Premium действует до: {premium_until}"
)

PREMIUM_FEATURE_SOON_TEXT = "🐀 Эта фича уже точит ножи на кухне. Скоро будет, двуногий."
PREMIUM_TRIAL_ALREADY_USED_TEXT = "🐀 Ты уже брал пробный кусочек, двуногий."
PREMIUM_TRIAL_CREATED_TEXT = (
    "🐀 Вот твой тестовый укус за {trial_price}₽:\n\n"
    "👉 {confirmation_url}\n\n"
    "После оплаты я открою тебе кухню на {trial_days} дня."
)
PREMIUM_BUY_CREATED_TEXT = (
    "🐀 Держи счёт, двуногий:\n\n"
    "👉 {confirmation_url}\n\n"
    "Оплати — и я открою тебе безлимитную кухню за {premium_monthly_price}₽/месяц."
)
PREMIUM_TRIAL_ACTIVATED_TEXT = (
    "🐀 Ты заплатил 1₽. Уважаю.\n\n"
    "Открываю кухню на 3 дня. Готовь, пока не надоест."
)
PREMIUM_MONTHLY_ACTIVATED_TEXT = (
    "🐀 Всё, теперь ты не двуногий, а почти шеф.\n\n"
    "Premium активирован. Готовь сколько хочешь."
)

ADMIN_ACCESS_DENIED_TEXT = "🐀 Тебе сюда нельзя, двуногий."
ADMIN_MENU_TEXT = (
    "🐀 Привет, Хозяин. Ты в админке Шеф-Рата.\n\n"
    "Что смотрим?"
)
ADMIN_DASHBOARD_TEXT = (
    "📊 ДАШБОРД ШЕФ-РАТ\n\n"
    "👥 Пользователи: {total_users}\n"
    "🆕 Новых сегодня: {new_today}\n"
    "🆕 Новых за 7 дней: {new_week}\n\n"
    "⭐ Premium: {premium_count}\n"
    "💰 MRR: {mrr}₽\n\n"
    "🍳 Генераций всего: {total_generations}\n"
    "🔥 Генераций сегодня: {generations_today}\n\n"
    "👥 Пришло по рефералке: {referred_users}\n"
    "📈 Конверсия в Premium: {premium_conversion}%"
)
ADMIN_USERS_SECTION_TEXT = "👥 Пользователи\n\nЧто смотрим, Хозяин?"
ADMIN_USERS_LIST_TEXT = "👥 Пользователи: страница {page}\n\n{items}"
ADMIN_USERS_EMPTY_TEXT = "🐀 В этом фильтре пока пусто."
ADMIN_USER_SEARCH_PROMPT_TEXT = "🐀 Кидай username или Telegram ID, Хозяин."
ADMIN_USER_NOT_FOUND_TEXT = "🐀 Не нашёл такого двуногого."
ADMIN_SEND_MESSAGE_PROMPT_TEXT = "🐀 Пиши текст, отправлю пользователю от имени бота."
ADMIN_SEND_MESSAGE_SUCCESS_TEXT = "🐀 Отправил. Доставка в крысином стиле."
ADMIN_USERS_SOON_TEXT = "🐀 Этот раздел уже в работе. Я его допиливаю лапами."

ADMIN_GENERATION_STATS_TEXT = (
    "🍳 Генерации рецептов\n\n"
    "📊 Всего успешных: {total_success}\n"
    "❌ Ошибок: {total_failed}\n"
    "📅 Сегодня: {today_success}\n"
    "⏱ Среднее время: {avg_generation_time_ms} мс"
)
ADMIN_GENERATION_SECTION_TEXT = "🍳 Генерации рецептов"
ADMIN_GENERATION_LAST_TEXT = "🍳 Последние генерации:\n\n{items}"
ADMIN_GENERATION_LAST_EMPTY_TEXT = "🐀 Пока нет успешных генераций."
ADMIN_GENERATION_ERRORS_TEXT = "❌ Последние ошибки:\n\n{items}"
ADMIN_GENERATION_ERRORS_EMPTY_TEXT = "🐀 Ошибок пока не поймали."

ADMIN_REFERRAL_STATS_TEXT = (
    "👥 Реферальная программа\n\n"
    "📊 Всего приглашённых: {total_referred}\n"
    "🎁 Всего выдано бонусов: {total_bonus_awarded}"
)
ADMIN_REFERRAL_SECTION_TEXT = "👥 Реферальная программа"
ADMIN_REFERRAL_TOP_TEXT = "🏆 Топ приглашающих:\n\n{items}"
ADMIN_REFERRAL_TOP_EMPTY_TEXT = "🐀 Топ пока пуст."
ADMIN_REFERRAL_PAIRS_TEXT = "🔗 Кто кого привёл:\n\n{items}"
ADMIN_REFERRAL_PAIRS_EMPTY_TEXT = "🐀 Пока никто никого не привёл."

ADMIN_PREMIUM_STATS_TEXT = (
    "⭐ Premium-статистика\n\n"
    "👥 Активных: {active_premium}\n"
    "🆕 Новых за месяц: {new_premium_month}\n"
    "💰 MRR: {mrr}₽\n"
    "⏳ Триалов активных: {active_trials}"
)
ADMIN_PREMIUM_SECTION_TEXT = "⭐ Список Premium: страница {page}\n\n{items}"
ADMIN_PREMIUM_EMPTY_TEXT = "🐀 Активных Premium пока нет."
ADMIN_PREMIUM_EXPIRING_TEXT = "📅 Истекают за 7 дней:\n\n{items}"
ADMIN_PREMIUM_EXPIRING_EMPTY_TEXT = "🐀 Никто не истекает в ближайшие 7 дней."
ADMIN_PREMIUM_PAYMENTS_TEXT = "💳 Последние платежи:\n\n{items}"
ADMIN_PREMIUM_PAYMENTS_EMPTY_TEXT = "🐀 Платежей пока нет."
ADMIN_BROADCAST_MENU_TEXT = "📨 Рассылка\n\nКому шлём, Хозяин?"
ADMIN_BROADCAST_SEGMENT_SELECTED_TEXT = (
    "🐀 Сегмент выбран: {segment_name}\n"
    "Получателей: {count}\n\n"
    "Пиши текст рассылки.\n\n"
    "Можно использовать переменные:\n"
    "{username}\n{first_name}\n{recipes_left}\n{bonus_recipes}\n\n"
    "Пример:\nПривет, {first_name}! У тебя осталось {recipes_left} рецептов."
)
ADMIN_BROADCAST_EMPTY_SEGMENT_TEXT = "🐀 В этом сегменте пусто. Некому слать."
ADMIN_BROADCAST_PREVIEW_TEXT = (
    "📨 Превью рассылки\n\n"
    "Сегмент: {segment_name}\n"
    "Получателей: {count}\n\n"
    "Текст:\n{preview}\n\n"
    "Отправляем?"
)
ADMIN_BROADCAST_CANCEL_TEXT = "🐀 Отбой. Рассылку не отправлял."
ADMIN_BROADCAST_DONE_TEXT = (
    "🐀 Рассылка закончена.\n\n"
    "✅ Отправлено: {success_count}\n"
    "❌ Ошибок: {failed_count}"
)
ADMIN_BROADCAST_TEXT_TOO_LONG = "🐀 Слишком жирный текст. Урежь до 3500 символов."
ADMIN_BROADCAST_TEXT_EMPTY = "🐀 Пустой текст не отправлю. Напиши хоть что-то."

GOAL_LABELS = {
    "lose": "похудеть",
    "gain": "набрать мышечную массу",
    "maintain": "поддерживать вес",
    "tasty": "просто вкусно питаться",
}

DIAGNOSIS_LABELS = {
    "diabetes_1": "диабет 1 типа",
    "diabetes_2": "диабет 2 типа",
    "hypertension": "гипертония",
    "celiac": "целиакия (глютен)",
    "lactose": "лактоза",
    "pancreatitis": "панкреатит",
    "gout": "подагра",
}

PROFILE_SAVED_TEXT = (
    "🐀 Принял. Теперь я знаю о тебе достаточно, чтобы не навредить.\n\n"
    "Твой профиль:\n"
    "{gender_icon} {gender_text}, {age} лет\n"
    "📏 {height} см / {weight} кг\n"
    "🎯 Цель: {goal}\n"
    "🩺 Ограничения: {diagnoses}\n\n"
    "🔥 Базовый метаболизм: {bmr} ккал/сутки\n"
    "🎯 Рекомендуемая норма: ~{daily_calories} ккал/сутки\n\n"
    "Теперь я готов работать. Чем займёмся?"
)

MAIN_MENU_TEXT = "🐀 Я тут шедевр слепил, двуногий. Выбирай, что готовим дальше."

UNDER_CONSTRUCTION_TEXT = (
    "🐀 Раздел в работе, двуногий. Я уже шуршу лапами, скоро будет шедевр. "
    "Крысы выживают стаями, так что не разбегайся."
)
BLOCKED_USER_TEXT = "🐀 Ты заблокирован, двуногий. Кухня закрыта."
COOK_STOP_WORDS_TEXT = (
    "🐀 Тут я лапы поднимаю, двуногий.\n\n"
    "С такими штуками — только к врачу. Я могу помогать с обычной едой и общими рецептами, но не назначаю лечебные диеты."
)

ADMIN_SETTINGS_TITLE_TEXT = (
    "⚙️ Настройки Шеф-Рата\n\n"
    "🍳 Базовый лимит: {free_monthly_limit}\n"
    "🎁 Бонус за 1–4 друга: {referral_bonus_first}\n"
    "🎁 Бонус с 5-го друга: {referral_bonus_after_fifth}\n"
    "💳 Premium: {premium_monthly_price}₽/мес\n"
    "🚀 Триал: {premium_trial_days} дня за {premium_trial_price}₽\n"
    "🚫 Стоп-слов: {stop_words_count}\n\n"
    "Что меняем, Хозяин?"
)
ADMIN_SETTINGS_ENTER_VALUE_TEXT = "🐀 Текущее значение: {current}\n\nВведи новое число."
ADMIN_SETTINGS_UPDATED_TEXT = "✅ Настройка изменена: {old} → {new}"
ADMIN_SETTINGS_INVALID_TEXT = "🐀 Значение кривое. Введи число в диапазоне {min_value}-{max_value}."
ADMIN_SETTINGS_TRIAL_MENU_TEXT = "🚀 Настройки триала\n\nЧто правим?"
ADMIN_SETTINGS_STOP_WORDS_TEXT = "🚫 Стоп-слова:\n\n{items}"
ADMIN_SETTINGS_STOP_WORDS_EMPTY = "🚫 Стоп-слова пока пустые."
ADMIN_SETTINGS_STOP_WORDS_ADDED = "✅ Добавил в стоп-слова: {word}"
ADMIN_SETTINGS_STOP_WORDS_EXISTS = "🐀 Это уже есть в стоп-словах."
ADMIN_SETTINGS_STOP_WORDS_REMOVED = "✅ Удалил из стоп-слов: {word}"
ADMIN_SETTINGS_STOP_WORDS_BAD_INDEX = "🐀 Такого номера нет. Выбирай аккуратнее."
ADMIN_SETTINGS_ASK_STOP_WORD_ADD = "🐀 Кидай слово или фразу для стоп-листа."
ADMIN_SETTINGS_ASK_STOP_WORD_REMOVE = "🐀 Введи номер слова, которое выкидываем из списка."
ADMIN_SETTINGS_WELCOME_CURRENT = "📝 Текущий welcome_text:\n\n{text}\n\nПришли новый текст (до 3500 символов)."
ADMIN_SETTINGS_WELCOME_UPDATED = "✅ Приветственный текст обновил."
ADMIN_SETTINGS_RESET_CONFIRM = "🐀 Хозяин, точно сбрасываем настройки к дефолту?"
ADMIN_SETTINGS_RESET_DONE = "✅ Настройки сброшены к дефолту."
