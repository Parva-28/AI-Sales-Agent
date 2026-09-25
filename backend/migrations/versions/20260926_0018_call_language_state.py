"""language switching during a call

Revision ID: 0018_call_language_state
Revises: 0017_crm_connections
Created: 2026-09-26 01:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0018_call_language_state'
down_revision: Union[str, Sequence[str], None] = '0017_crm_connections'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {c["name"] for c in inspector.get_columns("calls")}


def upgrade() -> None:
    # A database built by the old create_all() may already have the column.
    if "language_state" not in _existing():
        with op.batch_alter_table("calls") as batch:
            batch.add_column(sa.Column("language_state", sa.JSON(), nullable=True))


def downgrade() -> None:
    if "language_state" in _existing():
        with op.batch_alter_table("calls") as batch:
            batch.drop_column("language_state")
