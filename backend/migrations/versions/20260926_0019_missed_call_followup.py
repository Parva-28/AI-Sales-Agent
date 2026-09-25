"""missed-call follow-up: per-lead contact plan and a call's contact outcome

Revision ID: 0019_missed_call_followup
Revises: 0018_call_language_state
Created: 2026-09-26 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0019_missed_call_followup'
down_revision: Union[str, Sequence[str], None] = '0018_call_language_state'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _inspector():
    # A fresh inspector each time: a database stamped at an earlier revision
    # may already carry some of these objects from the old create_all().
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return inspector


def _tables() -> set[str]:
    return set(_inspector().get_table_names())


def _columns(table: str) -> set[str]:
    return {c["name"] for c in _inspector().get_columns(table)}


def upgrade() -> None:
    call_columns = _columns("calls")
    with op.batch_alter_table("calls") as batch:
        if "contact_outcome" not in call_columns:
            batch.add_column(sa.Column("contact_outcome", sa.String(length=40), nullable=True))
        if "dial_purpose" not in call_columns:
            batch.add_column(sa.Column("dial_purpose", sa.String(length=20), nullable=True))

    if "contact_plans" not in _tables():
        op.create_table(
            "contact_plans",
            sa.Column("id", sa.String(length=40), nullable=False),
            sa.Column("tenant_id", sa.String(length=40), nullable=False),
            sa.Column("lead_id", sa.String(length=40), nullable=False),
            sa.Column("campaign_id", sa.String(length=40), nullable=True),
            sa.Column("state", sa.String(length=30), nullable=False),
            sa.Column("last_call_id", sa.String(length=40), nullable=True),
            sa.Column("last_outcome", sa.String(length=40), nullable=True),
            sa.Column("last_attempt_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("next_source", sa.String(length=20), nullable=True),
            sa.Column("retry_reason", sa.String(length=40), nullable=True),
            sa.Column("proposed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("pending_day", sa.String(length=10), nullable=True),
            sa.Column("pending_part", sa.String(length=12), nullable=True),
            sa.Column("sms_phone", sa.String(length=40), nullable=True),
            sa.Column("last_sms_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_inbound_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("auto_replies", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("callback_call_id", sa.String(length=40), nullable=True),
            sa.Column("stop_reason", sa.String(length=40), nullable=True),
            sa.Column("note", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("tenant_id", "lead_id", name="uq_contact_plan_lead"),
        )
        op.create_index("ix_contact_plans_tenant_id", "contact_plans", ["tenant_id"])
        op.create_index("ix_contact_plans_lead_id", "contact_plans", ["lead_id"])
        op.create_index("ix_contact_plans_state", "contact_plans", ["state"])
        op.create_index("ix_contact_plans_next_attempt_at", "contact_plans", ["next_attempt_at"])


def downgrade() -> None:
    if "contact_plans" in _tables():
        op.drop_table("contact_plans")
    call_columns = _columns("calls")
    with op.batch_alter_table("calls") as batch:
        if "dial_purpose" in call_columns:
            batch.drop_column("dial_purpose")
        if "contact_outcome" in call_columns:
            batch.drop_column("contact_outcome")
