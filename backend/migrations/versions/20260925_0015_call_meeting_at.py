"""meeting time agreed on an AI call

Revision ID: 0015_call_meeting_at
Revises: 0014_merge_buyer_channels
Created: 2026-09-25 01:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0015_call_meeting_at'
down_revision: Union[str, Sequence[str], None] = '0014_merge_buyer_channels'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {c["name"] for c in inspector.get_columns("calls")}


def upgrade() -> None:
    # A database built by the old create_all() may already have the column.
    if "meeting_at" not in _existing():
        with op.batch_alter_table("calls") as batch:
            batch.add_column(sa.Column("meeting_at", sa.DateTime(timezone=True), nullable=True))
            batch.create_index("ix_calls_meeting_at", ["meeting_at"])


def downgrade() -> None:
    if "meeting_at" in _existing():
        with op.batch_alter_table("calls") as batch:
            batch.drop_index("ix_calls_meeting_at")
            batch.drop_column("meeting_at")
