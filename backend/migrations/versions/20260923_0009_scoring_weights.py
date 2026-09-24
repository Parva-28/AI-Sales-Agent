"""per-workspace lead scoring weights

Revision ID: 0009_scoring_weights
Revises: 0008_campaign_regions
Created: 2026-09-23 14:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0009_scoring_weights'
down_revision: Union[str, None] = '0008_campaign_regions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _existing() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {c["name"] for c in inspector.get_columns("tenants")}


def upgrade() -> None:
    # A database built by the old create_all() may already have the column but be
    # stamped at the baseline (see app/db.py), so add it only when it is missing.
    if "scoring_weights" not in _existing():
        with op.batch_alter_table("tenants") as batch:
            batch.add_column(sa.Column("scoring_weights", sa.JSON(), nullable=True))


def downgrade() -> None:
    if "scoring_weights" in _existing():
        with op.batch_alter_table("tenants") as batch:
            batch.drop_column("scoring_weights")
