"""Сервис базовой админ-логики и метрик."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import settings
from bot.database.models import AdminLog, Generation, PremiumPayment, Referral, User
from bot.services.premium_service import is_premium_active
from bot.services.recipe_limit_service import get_recipe_limits
from bot.services.settings_service import get_int_setting

logger = logging.getLogger(__name__)


def is_admin(telegram_id: int) -> bool:
    """Функция проверяет, входит ли пользователь в список администраторов."""
    return telegram_id in settings.admin_ids


async def log_admin_action(
    session: AsyncSession,
    admin_id: int,
    action: str,
    details: dict | None = None,
) -> None:
    """Функция сохраняет запись о действии администратора в таблицу admin_logs."""
    session.add(AdminLog(admin_id=admin_id, action=action, details=details or {}))
    await session.flush()
    logger.info("admin_action | admin_id=%s | action=%s | details=%s", admin_id, action, details or {})


async def get_dashboard_metrics(session: AsyncSession) -> dict:
    """Функция собирает агрегированные метрики для дашборда админки."""
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)

    total_users = int((await session.scalar(select(func.count()).select_from(User))) or 0)
    new_today = int((await session.scalar(select(func.count()).select_from(User).where(User.created_at >= day_start))) or 0)
    new_week = int((await session.scalar(select(func.count()).select_from(User).where(User.created_at >= week_ago))) or 0)

    premium_users = list((await session.scalars(select(User).where(User.is_premium.is_(True)))).all())
    premium_count = sum(1 for user in premium_users if is_premium_active(user))
    premium_price = await get_int_setting(session, "premium_monthly_price", 790)
    mrr = premium_count * premium_price

    total_generations = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.is_success.is_(True)))) or 0)
    generations_today = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.created_at >= day_start, Generation.is_success.is_(True)))) or 0)

    referred_users = int((await session.scalar(select(func.count()).select_from(User).where(User.referrer_id.is_not(None)))) or 0)
    premium_conversion = round((premium_count / total_users * 100), 2) if total_users > 0 else 0.0

    return {
        "total_users": total_users,
        "new_today": new_today,
        "new_week": new_week,
        "premium_count": premium_count,
        "mrr": mrr,
        "total_generations": total_generations,
        "generations_today": generations_today,
        "referred_users": referred_users,
        "premium_conversion": premium_conversion,
    }


async def get_users_list(session: AsyncSession, filter_name: str, page: int, per_page: int) -> tuple[list[dict], int]:
    """Функция возвращает список пользователей с фильтрацией и пагинацией."""
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    conditions = []
    if filter_name == "premium":
        conditions.append(User.is_premium.is_(True))
    elif filter_name == "free":
        conditions.append(User.is_premium.is_(False))
    elif filter_name == "today":
        conditions.append(User.created_at >= day_start)

    total_query = select(func.count()).select_from(User)
    if conditions:
        total_query = total_query.where(and_(*conditions))
    total = int((await session.scalar(total_query)) or 0)

    users_query = select(User)
    if conditions:
        users_query = users_query.where(and_(*conditions))
    users = list(
        (
            await session.scalars(
                users_query.order_by(desc(User.created_at)).offset(page * per_page).limit(per_page)
            )
        ).all()
    )

    result = []
    for user in users:
        generation_count = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.user_id == user.telegram_id, Generation.is_success.is_(True)))) or 0)
        result.append({
            "telegram_id": user.telegram_id,
            "username": user.username,
            "first_name": user.first_name,
            "status": "Premium" if is_premium_active(user) else "Free",
            "referral_count": user.referral_count,
            "generation_count": generation_count,
        })

    return result, total


async def get_user_details(session: AsyncSession, telegram_id: int) -> dict | None:
    """Функция возвращает подробные данные пользователя для карточки админки."""
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user is None:
        return None

    generation_count = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.user_id == user.telegram_id, Generation.is_success.is_(True)))) or 0)

    referrer = None
    if user.referrer_id:
        referrer = await session.scalar(select(User).where(User.telegram_id == user.referrer_id))

    return {
        "user": user,
        "generation_count": generation_count,
        "referrer": referrer,
    }


async def search_user(session: AsyncSession, query: str) -> User | None:
    """Функция ищет пользователя по telegram_id или username."""
    q = query.strip().lstrip("@")
    if not q:
        return None

    if q.isdigit():
        return await session.scalar(select(User).where(User.telegram_id == int(q)))

    return await session.scalar(select(User).where(func.lower(User.username) == q.lower()))


async def toggle_user_block(session: AsyncSession, telegram_id: int) -> User | None:
    """Функция переключает статус блокировки пользователя."""
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user is None:
        return None
    user.is_blocked = not user.is_blocked
    await session.flush()
    return user


async def get_generation_stats(session: AsyncSession) -> dict:
    """Функция возвращает агрегированную статистику генераций."""
    now = datetime.now(timezone.utc)
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    total_success = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.is_success.is_(True)))) or 0)
    total_failed = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.is_success.is_(False)))) or 0)
    today_success = int((await session.scalar(select(func.count()).select_from(Generation).where(Generation.is_success.is_(True), Generation.created_at >= day_start))) or 0)
    avg_generation_time_ms = int((await session.scalar(select(func.avg(Generation.generation_time_ms)).where(Generation.is_success.is_(True)))) or 0)

    return {
        "total_success": total_success,
        "total_failed": total_failed,
        "today_success": today_success,
        "avg_generation_time_ms": avg_generation_time_ms,
    }


async def get_last_generations(session: AsyncSession, limit: int) -> list[Generation]:
    """Функция возвращает последние успешные генерации."""
    return list((await session.scalars(select(Generation).where(Generation.is_success.is_(True)).order_by(desc(Generation.created_at)).limit(limit))).all())


async def get_generation_chart(session: AsyncSession, days: int = 7) -> list[tuple[datetime, int]]:
    """Функция возвращает данные по успешным генерациям за последние дни."""
    start_date = datetime.now(timezone.utc) - timedelta(days=days - 1)
    rows = list(
        (
            await session.execute(
                select(func.date_trunc("day", Generation.created_at).label("day"), func.count().label("cnt"))
                .where(Generation.created_at >= start_date, Generation.is_success.is_(True))
                .group_by("day")
                .order_by("day")
            )
        ).all()
    )
    return [(row.day, int(row.cnt)) for row in rows]


async def get_failed_generations(session: AsyncSession, limit: int) -> list[Generation]:
    """Функция возвращает последние неуспешные генерации."""
    return list((await session.scalars(select(Generation).where(Generation.is_success.is_(False)).order_by(desc(Generation.created_at)).limit(limit))).all())


async def get_referral_stats(session: AsyncSession) -> dict:
    """Функция возвращает агрегированные метрики реферальной программы."""
    total_referred = int((await session.scalar(select(func.count()).select_from(Referral))) or 0)
    total_bonus_awarded = int((await session.scalar(select(func.coalesce(func.sum(Referral.bonus_awarded), 0)))) or 0)
    return {"total_referred": total_referred, "total_bonus_awarded": total_bonus_awarded}


async def get_top_referrers(session: AsyncSession, limit: int) -> list[User]:
    """Функция возвращает топ пользователей по количеству приглашённых друзей."""
    return list((await session.scalars(select(User).where(User.referral_count > 0).order_by(desc(User.referral_count)).limit(limit))).all())


async def get_last_referral_pairs(session: AsyncSession, limit: int) -> list[Referral]:
    """Функция возвращает последние реферальные связи."""
    return list((await session.scalars(select(Referral).order_by(desc(Referral.created_at)).limit(limit))).all())


async def get_premium_stats(session: AsyncSession) -> dict:
    """Функция возвращает статистику по премиум-подпискам."""
    now = datetime.now(timezone.utc)
    month_ago = now - timedelta(days=30)

    premium_users = list((await session.scalars(select(User).where(User.is_premium.is_(True)))).all())
    active_premium = sum(1 for user in premium_users if is_premium_active(user))

    new_premium_month = int((await session.scalar(select(func.count()).select_from(PremiumPayment).where(PremiumPayment.status == "succeeded", PremiumPayment.created_at >= month_ago))) or 0)
    active_trials = int((await session.scalar(select(func.count()).select_from(User).where(User.is_premium.is_(True), User.trial_used.is_(True), User.premium_until > now))) or 0)

    return {
        "active_premium": active_premium,
        "new_premium_month": new_premium_month,
        "mrr": active_premium * (await get_int_setting(session, "premium_monthly_price", 790)),
        "active_trials": active_trials,
    }


async def get_premium_users(session: AsyncSession, page: int, per_page: int) -> tuple[list[User], int]:
    """Функция возвращает пользователей с активным премиумом с пагинацией."""
    users_all = list((await session.scalars(select(User).where(User.is_premium.is_(True)).order_by(desc(User.premium_until)))).all())
    users = [u for u in users_all if is_premium_active(u)]
    total = len(users)
    start = page * per_page
    end = start + per_page
    return users[start:end], total


async def get_expiring_premium(session: AsyncSession, days: int = 7) -> list[User]:
    """Функция возвращает пользователей, у которых premium истекает в ближайшие дни."""
    now = datetime.now(timezone.utc)
    end = now + timedelta(days=days)
    users = list((await session.scalars(select(User).where(User.is_premium.is_(True), User.premium_until.is_not(None), User.premium_until >= now, User.premium_until <= end).order_by(User.premium_until))).all())
    return [u for u in users if is_premium_active(u)]


async def get_last_payments(session: AsyncSession, limit: int) -> list[PremiumPayment]:
    """Функция возвращает последние платежи premium."""
    return list((await session.scalars(select(PremiumPayment).order_by(desc(PremiumPayment.created_at)).limit(limit))).all())


async def get_broadcast_recipients(
    segment: str,
    session: AsyncSession,
    diagnosis: str | None = None,
) -> list[User]:
    """Функция возвращает список получателей рассылки по сегменту."""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    base_query = select(User).where(User.is_blocked.is_(False))

    if segment == "all":
        users = list((await session.scalars(base_query.order_by(desc(User.created_at)))).all())
        return users

    if segment == "free":
        users = list((await session.scalars(base_query.order_by(desc(User.created_at)))).all())
        return [u for u in users if not is_premium_active(u)]

    if segment == "premium":
        users = list((await session.scalars(base_query.where(User.is_premium.is_(True)).order_by(desc(User.created_at)))).all())
        return [u for u in users if is_premium_active(u)]

    if segment == "inactive_7":
        return list((await session.scalars(base_query.where(User.updated_at <= week_ago).order_by(desc(User.updated_at)))).all())

    if segment == "diagnosis" and diagnosis:
        users = list((await session.scalars(base_query.where(User.diagnoses.is_not(None)).order_by(desc(User.created_at)))).all())
        result: list[User] = []
        for user in users:
            if diagnosis in (user.diagnoses or ""):
                result.append(user)
        return result

    return []


async def render_broadcast_text(template: str, user: User, session: AsyncSession) -> str:
    """Функция подставляет поддерживаемые переменные в шаблон текста рассылки."""
    limits = await get_recipe_limits(user, session)
    recipes_left = "безлимит" if limits["is_premium"] else str(limits["total_left"])

    first_name = (user.first_name or "").strip() or "двуногий"
    username = (user.username or "").strip() or "двуногий"

    rendered = (
        template.replace("{username}", username)
        .replace("{first_name}", first_name)
        .replace("{recipes_left}", recipes_left)
        .replace("{bonus_recipes}", str(user.bonus_recipes))
    )
    return rendered
