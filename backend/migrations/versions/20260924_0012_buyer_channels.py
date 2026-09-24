"""where each business's buyers post, as chosen by the AI

Revision ID: 0012_buyer_channels
Revises: 0011_merge_heads
Created: 2026-09-24 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0012_buyer_channels'
down_revision: Union[str, Sequence[str], None] = '0011_merge_heads'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("business_profiles")}


def upgrade() -> None:
    # A database built by the old create_all() may already have the column but be
    # stamped at the baseline (see app/db.py), so add it only when it is missing.
    if "buyer_channels" not in _existing():
        with op.batch_alter_table("business_profiles") as batch:
            batch.add_column(sa.Column("buyer_channels", sa.JSON(), nullable=True))


def downgrade() -> None:
    if "buyer_channels" in _existing():
        with op.batch_alter_table("business_profiles") as batch:
            batch.drop_column("buyer_channels")
