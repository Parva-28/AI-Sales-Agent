"""live handoff transfer number

Revision ID: 0007_handoff_number
Revises: 0006_call_retries
Created: 2026-09-23 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0007_handoff_number'
down_revision: Union[str, None] = '0006_call_retries'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMN = sa.Column("handoff_number", sa.String(length=32), nullable=True)


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("tenants")}


def upgrade() -> None:
    # A database built by the old create_all() may already have the column but be
    # stamped at the baseline (see app/db.py), so add it only when it is missing.
    if "handoff_number" not in _existing():
        with op.batch_alter_table("tenants") as batch:
            batch.add_column(COLUMN)


def downgrade() -> None:
    if "handoff_number" in _existing():
        with op.batch_alter_table("tenants") as batch:
            batch.drop_column("handoff_number")
