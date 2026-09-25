"""connections to CRMs other than HubSpot (Zoho CRM, Pipedrive)

Revision ID: 0017_crm_connections
Revises: 0016_booking_handoff
Created: 2026-09-25 23:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0017_crm_connections'
down_revision: Union[str, Sequence[str], None] = '0016_booking_handoff'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return set(inspector.get_table_names())


def upgrade() -> None:
    # A new table only: code from before this revision never reads it, so the
    # migration can run ahead of the deploy that uses it.
    if "crm_connections" in _tables():
        return
    op.create_table(
        "crm_connections",
        sa.Column("id", sa.String(length=40), nullable=False),
        sa.Column("tenant_id", sa.String(length=40), nullable=False),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("credentials_enc", sa.Text(), nullable=False),
        sa.Column("api_base", sa.String(length=200), nullable=False),
        sa.Column("account_label", sa.String(length=200), nullable=False),
        sa.Column("access_token_enc", sa.Text(), nullable=True),
        sa.Column("access_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(length=300), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "provider", name="uq_crm_connection_provider"),
    )
    with op.batch_alter_table("crm_connections") as batch:
        batch.create_index("ix_crm_connections_tenant_id", ["tenant_id"])


def downgrade() -> None:
    if "crm_connections" in _tables():
        op.drop_table("crm_connections")
