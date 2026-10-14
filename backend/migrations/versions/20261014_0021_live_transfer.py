"""live transfer: who takes transfers, when they are available, and how each transfer went

Revision ID: 0021_live_transfer
Revises: 0020_contact_discovery
Created: 2026-10-14 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0021_live_transfer'
down_revision: Union[str, Sequence[str], None] = '0020_contact_discovery'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tenant_columns() -> list[sa.Column]:
    return [
        sa.Column("handoff_name", sa.String(length=80), nullable=True),
        # Existing workspaces keep transferring exactly as before: available, at any hour.
        sa.Column("handoff_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("handoff_hours", sa.JSON(), nullable=True),
    ]


def _call_columns() -> list[sa.Column]:
    return [
        sa.Column("transfer_status", sa.String(length=20), nullable=True),
        sa.Column("transferred_at", sa.DateTime(timezone=True), nullable=True),
    ]


def _columns(table: str) -> set[str]:
    # A fresh inspector each time: a database stamped at an earlier revision may
    # already carry some of these columns from the old create_all().
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {c["name"] for c in inspector.get_columns(table)}


def upgrade() -> None:
    for table, columns in (("tenants", _tenant_columns()), ("calls", _call_columns())):
        existing = _columns(table)
        missing = [c for c in columns if c.name not in existing]
        if missing:
            with op.batch_alter_table(table) as batch:
                for column in missing:
                    batch.add_column(column)


def downgrade() -> None:
    for table, columns in (("calls", _call_columns()), ("tenants", _tenant_columns())):
        existing = _columns(table)
        present = [c.name for c in columns if c.name in existing]
        if present:
            with op.batch_alter_table(table) as batch:
                for name in present:
                    batch.drop_column(name)
