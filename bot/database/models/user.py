"""Модель пользователя."""

from datetime import datetime
import uuid

from sqlalchemy import BigInteger, Boolean, DateTime, Float, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from bot.database.base import Base


class User(Base):
    """ORM-модель пользователя Telegram-бота."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    gender: Mapped[str | None] = mapped_column(String(16), nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weight: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goal: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    diagnoses: Mapped[str | None] = mapped_column(Text, nullable=True)
    bmr: Mapped[float | None] = mapped_column(Float, nullable=True)
    daily_calories: Mapped[int | None] = mapped_column(Integer, nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    base_recipes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    bonus_recipes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    used_recipes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_recipes_reset: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    is_premium: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    premium_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    trial_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    referrer_id: Mapped[int | None] = mapped_column(BigInteger, index=True, nullable=True)
    referral_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    referral_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
