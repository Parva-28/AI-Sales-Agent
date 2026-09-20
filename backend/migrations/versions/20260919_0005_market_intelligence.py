"""lead market intelligence

Revision ID: 0005_market_intel
Revises: 0004_deliveries
Created: 2026-09-19 16:05:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0005_market_intel'
down_revision: Union[str, None] = '0004_deliveries'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_column(name: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return any(c["name"] == name for c in inspector.get_columns("leads"))


def upgrade() -> None:
    # A database created by the old create_all() already carries every current
    # model column but gets stamped at the baseline when a later table is missing
    # (see app/db.py). Adding a column it already has would abort that upgrade, so
    # check first — the schema, not the recorded revision, is the source of truth.
    if not _has_column("market_intelligence"):
        with op.batch_alter_table("leads") as batch:
            batch.add_column(sa.Column("market_intelligence", sa.JSON(), nullable=True))


def downgrade() -> None:
    if _has_column("market_intelligence"):
        with op.batch_alter_table("leads") as batch:
            batch.drop_column("market_intelligence")
