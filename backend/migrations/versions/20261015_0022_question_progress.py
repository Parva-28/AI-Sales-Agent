"""qualifying questions: how far the call has got, and which were given up on

Revision ID: 0022_question_progress
Revises: 0021_live_transfer
Created: 2026-10-15 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0022_question_progress'
down_revision: Union[str, Sequence[str], None] = '0021_live_transfer'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _call_columns() -> list[sa.Column]:
    return [sa.Column("question_state", sa.JSON(), nullable=True)]


def _columns(table: str) -> set[str]:
    # A fresh inspector each time, as in 0021: a database stamped earlier may already have it.
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    existing = _columns("calls")
    missing = [c for c in _call_columns() if c.name not in existing]
    if missing:
        with op.batch_alter_table("calls") as batch:
            for column in missing:
                batch.add_column(column)


def downgrade() -> None:
    existing = _columns("calls")
    present = [c.name for c in _call_columns() if c.name in existing]
    if present:
        with op.batch_alter_table("calls") as batch:
            for name in present:
                batch.drop_column(name)
