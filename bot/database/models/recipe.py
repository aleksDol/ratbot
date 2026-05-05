"""Модель рецепта."""

from datetime import datetime
import uuid

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from bot.database.base import Base


class Recipe(Base):
    """ORM-модель сохранённого рецепта пользователя."""

    __tablename__ = "recipes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    cooking_time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    difficulty: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)

    ingredients: Mapped[list[dict]] = mapped_column(JSONB, nullable=False)
    steps: Mapped[list[str]] = mapped_column(JSONB, nullable=False)

    calories: Mapped[int | None] = mapped_column(Integer, nullable=True)
    proteins: Mapped[float | None] = mapped_column(Float, nullable=True)
    fats: Mapped[float | None] = mapped_column(Float, nullable=True)
    carbs: Mapped[float | None] = mapped_column(Float, nullable=True)

    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    suitable_for_diagnoses: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    warnings: Mapped[list[str] | None] = mapped_column(JSONB, nullable=True)
    source_ingredients: Mapped[str] = mapped_column(Text, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
