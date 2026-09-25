"""booking link texted to a prospect who asks for a person

Revision ID: 0016_booking_handoff
Revises: 0015_call_meeting_at
Created: 2026-09-25 11:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0016_booking_handoff'
down_revision: Union[str, Sequence[str], None] = '0015_call_meeting_at'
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
    tenant_columns = _columns("tenants")
    with op.batch_alter_table("tenants") as batch:
        if "calendly_event_url" not in tenant_columns:
            batch.add_column(sa.Column("calendly_event_url", sa.String(length=300), nullable=True))
        if "booking_followup_minutes" not in tenant_columns:
            batch.add_column(sa.Column("booking_followup_minutes", sa.Integer(), nullable=True))
        if "booking_max_followups" not in tenant_columns:
            batch.add_column(sa.Column("booking_max_followups", sa.Integer(), nullable=True))

    if "booking_invite_id" not in _columns("calls"):
        with op.batch_alter_table("calls") as batch:
            batch.add_column(sa.Column("booking_invite_id", sa.String(length=40), nullable=True))
            batch.create_index("ix_calls_booking_invite_id", ["booking_invite_id"])

    if "booking_invites" not in _tables():
        op.create_table(
            "booking_invites",
            sa.Column("id", sa.String(length=40), nullable=False),
            sa.Column("tenant_id", sa.String(length=40), nullable=False),
            sa.Column("lead_id", sa.String(length=40), nullable=False),
            sa.Column("campaign_id", sa.String(length=40), nullable=True),
            sa.Column("source_call_id", sa.String(length=40), nullable=False),
            sa.Column("token", sa.String(length=64), nullable=False),
            sa.Column("phone", sa.String(length=40), nullable=False),
            sa.Column("reason", sa.String(length=40), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("consent_recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("first_opened_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_opened_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("booked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("calendly_event_uri", sa.String(length=300), nullable=True),
            sa.Column("calendly_invitee_uri", sa.String(length=300), nullable=True),
            sa.Column("meeting_start_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("match_method", sa.String(length=20), nullable=True),
            sa.Column("followup_count", sa.Integer(), nullable=False),
            sa.Column("next_followup_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("followup_lease_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_followup_call_id", sa.String(length=40), nullable=True),
            sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("stop_reason", sa.String(length=40), nullable=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("error", sa.String(length=300), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("source_call_id", name="uq_booking_invite_call"),
        )
        with op.batch_alter_table("booking_invites") as batch:
            batch.create_index("ix_booking_invites_tenant_id", ["tenant_id"])
            batch.create_index("ix_booking_invites_lead_id", ["lead_id"])
            batch.create_index("ix_booking_invites_source_call_id", ["source_call_id"])
            batch.create_index("ix_booking_invites_token", ["token"], unique=True)
            batch.create_index("ix_booking_invites_status", ["status"])
            batch.create_index("ix_booking_invites_next_followup_at", ["next_followup_at"])
            batch.create_index("ix_booking_invites_created_at", ["created_at"])

    if "sms_messages" not in _tables():
        op.create_table(
            "sms_messages",
            sa.Column("id", sa.String(length=40), nullable=False),
            sa.Column("tenant_id", sa.String(length=40), nullable=False),
            sa.Column("booking_invite_id", sa.String(length=40), nullable=True),
            sa.Column("lead_id", sa.String(length=40), nullable=True),
            sa.Column("direction", sa.String(length=10), nullable=False, server_default="outbound"),
            sa.Column("purpose", sa.String(length=20), nullable=False),
            sa.Column("provider", sa.String(length=20), nullable=False),
            sa.Column("provider_message_id", sa.String(length=64), nullable=True),
            sa.Column("recipient", sa.String(length=40), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("provider_state", sa.String(length=20), nullable=False),
            sa.Column("idempotency_key", sa.String(length=120), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False),
            sa.Column("next_check_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.String(length=300), nullable=False),
            sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("tenant_id", "idempotency_key", name="uq_sms_idempotency"),
        )
        with op.batch_alter_table("sms_messages") as batch:
            batch.create_index("ix_sms_messages_tenant_id", ["tenant_id"])
            batch.create_index("ix_sms_messages_booking_invite_id", ["booking_invite_id"])
            batch.create_index("ix_sms_messages_lead_id", ["lead_id"])
            batch.create_index("ix_sms_messages_provider_message_id", ["provider_message_id"])
            batch.create_index("ix_sms_messages_status", ["status"])
            batch.create_index("ix_sms_messages_next_check_at", ["next_check_at"])
            batch.create_index("ix_sms_messages_created_at", ["created_at"])
    elif "direction" not in _columns("sms_messages"):
        # Built by an earlier draft of this revision; every row there is outbound.
        with op.batch_alter_table("sms_messages") as batch:
            batch.add_column(sa.Column("direction", sa.String(length=10), nullable=False,
                                       server_default="outbound"))


def downgrade() -> None:
    tables = _tables()
    if "sms_messages" in tables:
        op.drop_table("sms_messages")
    if "booking_invites" in tables:
        op.drop_table("booking_invites")
    if "booking_invite_id" in _columns("calls"):
        with op.batch_alter_table("calls") as batch:
            batch.drop_index("ix_calls_booking_invite_id")
            batch.drop_column("booking_invite_id")
    tenant_columns = _columns("tenants")
    with op.batch_alter_table("tenants") as batch:
        for name in ("booking_max_followups", "booking_followup_minutes", "calendly_event_url"):
            if name in tenant_columns:
                batch.drop_column(name)
