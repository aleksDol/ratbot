"""add_bot_settings

Revision ID: 0003_add_bot_settings
Revises: 0002_add_onboarding_completed
Create Date: 2026-05-05 00:20:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0003_add_bot_settings"
down_revision: Union[str, None] = "0002_add_onboarding_completed"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Функция создаёт таблицу динамических настроек бота."""
    op.create_table(
        "bot_settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("value_type", sa.String(length=16), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key"),
    )
    op.create_index(op.f("ix_bot_settings_key"), "bot_settings", ["key"], unique=True)


def downgrade() -> None:
    """Функция удаляет таблицу динамических настроек бота."""
    op.drop_index(op.f("ix_bot_settings_key"), table_name="bot_settings")
    op.drop_table("bot_settings")
