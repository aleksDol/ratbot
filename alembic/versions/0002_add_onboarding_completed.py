"""add_onboarding_completed

Revision ID: 0002_add_onboarding_completed
Revises: 0001_initial_schema
Create Date: 2026-05-04 00:10:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0002_add_onboarding_completed"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Функция добавляет флаг завершения онбординга пользователю."""
    op.add_column("users", sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.create_index(op.f("ix_users_onboarding_completed"), "users", ["onboarding_completed"], unique=False)


def downgrade() -> None:
    """Функция откатывает флаг завершения онбординга пользователя."""
    op.drop_index(op.f("ix_users_onboarding_completed"), table_name="users")
    op.drop_column("users", "onboarding_completed")
