"""standalone call retries and voicemail flag

Revision ID: 0006_call_retries
Revises: 0005_market_intel
Created: 2026-09-20 00:20:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0006_call_retries'
down_revision: Union[str, None] = '0005_market_intel'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = {
    "attempt_number": sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1"),
    "next_retry_at": sa.Column("next_retry_at", sa.DateTime(timezone=True), nullable=True),
    "retry_cancelled": sa.Column("retry_cancelled", sa.Boolean(), nullable=False, server_default=sa.false()),
    "voicemail_left": sa.Column("voicemail_left", sa.Boolean(), nullable=False, server_default=sa.false()),
}


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("calls")}


def upgrade() -> None:
    # A database built by the old create_all() already has these columns but can be
    # stamped at the baseline (see app/db.py), so add only what is missing.
    have = _existing()
    with op.batch_alter_table("calls") as batch:
        for name, column in COLUMNS.items():
            if name not in have:
                batch.add_column(column)
    if "next_retry_at" not in have:
        op.create_index("ix_calls_next_retry_at", "calls", ["next_retry_at"])


def downgrade() -> None:
    have = _existing()
    try:
        op.drop_index("ix_calls_next_retry_at", table_name="calls")
    except Exception:  # index may not exist on a partially upgraded database
        pass
    with op.batch_alter_table("calls") as batch:
        for name in COLUMNS:
            if name in have:
                batch.drop_column(name)
