"""merge the buyer-channels and durable-jobs heads

Two lines of work branched from 0011_merge_heads: buyer channel planning
(0012_buyer_channels) and the recovery approval / durable jobs chain that ends
at 0013_durable_jobs. Alembic cannot resolve "head" while both exist, and
scripts/migrate.py refuses to run. This revision joins them; it carries no DDL
of its own.

A database already at 0013_durable_jobs upgrades by applying 0012_buyer_channels
and then this revision.

Revision ID: 0014_merge_buyer_channels
Revises: 0013_durable_jobs, 0012_buyer_channels
Created: 2026-09-25 00:00:00.000000
"""
from typing import Sequence, Union


revision: str = '0014_merge_buyer_channels'
down_revision: Union[str, Sequence[str], None] = ('0013_durable_jobs', '0012_buyer_channels')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No schema change: this revision exists only to join the two branches."""


def downgrade() -> None:
    """No schema change: this revision exists only to join the two branches."""
