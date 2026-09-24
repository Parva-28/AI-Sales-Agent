"""merge the call-drop recovery and continuous discovery heads

Two lines of work branched from 0006_call_retries: the call-drop recovery tables
(0007_call_drop_recovery) and the handoff/regions/scoring/discovery chain that
ends at 0010_continuous_default. Alembic cannot resolve "head" while both exist,
so app.db's startup upgrade fails. This revision joins them; it carries no DDL
of its own.

Revision ID: 0011_merge_heads
Revises: 0007_call_drop_recovery, 0010_continuous_default
Created: 2026-09-24 13:22:33.790829
"""
from typing import Sequence, Union


revision: str = '0011_merge_heads'
down_revision: Union[str, Sequence[str], None] = ('0007_call_drop_recovery', '0010_continuous_default')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """No schema change: this revision exists only to join the two branches."""


def downgrade() -> None:
    """No schema change: this revision exists only to join the two branches."""
