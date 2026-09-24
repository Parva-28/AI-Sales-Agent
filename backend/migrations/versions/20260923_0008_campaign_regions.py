"""campaign region targeting

Revision ID: 0008_campaign_regions
Revises: 0007_handoff_number
Created: 2026-09-23 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0008_campaign_regions'
down_revision: Union[str, None] = '0007_handoff_number'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("campaigns")}


def upgrade() -> None:
    # A database built by the old create_all() may already have the column but be
    # stamped at the baseline (see app/db.py), so add it only when it is missing.
    if "target_regions" not in _existing():
        with op.batch_alter_table("campaigns") as batch:
            batch.add_column(sa.Column("target_regions", sa.JSON(), nullable=True))


def downgrade() -> None:
    if "target_regions" in _existing():
        with op.batch_alter_table("campaigns") as batch:
            batch.drop_column("target_regions")
