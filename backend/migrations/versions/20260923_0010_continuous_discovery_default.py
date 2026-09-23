"""continuous discovery on every plan

Journey step 8 says the AI discovers continuously; it was previously limited to
Growth and above, so workspaces created before this keep it switched off. Turn it
on for the ones that have Lead Generation, leaving anyone who deliberately turned
it off on a plan that allowed it — Growth and Enterprise — as they were.

Revision ID: 0010_continuous_default
Revises: 0009_scoring_weights
Created: 2026-09-23 18:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0010_continuous_default'
down_revision: Union[str, None] = '0009_scoring_weights'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(sa.text(
        "UPDATE tenants SET continuous_discovery = true "
        "WHERE lead_gen_enabled = true AND plan IN ('trial', 'starter')"
    ))


def downgrade() -> None:
    op.execute(sa.text(
        "UPDATE tenants SET continuous_discovery = false WHERE plan IN ('trial', 'starter')"
    ))
