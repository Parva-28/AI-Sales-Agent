"""call-drop recovery: workflows, email messages, reply analyses, suppressions

Revision ID: 0007_call_drop_recovery
Revises: 0006_call_retries
Created: 2026-09-23 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0007_call_drop_recovery'
down_revision: Union[str, None] = '0006_call_retries'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Per-campaign overrides. All nullable: NULL means "use the platform default",
# so raising a default moves every campaign that never set its own value.
CAMPAIGN_COLUMNS = {
    "recovery_enabled": sa.Column("recovery_enabled", sa.Boolean(), nullable=True),
    "recovery_disconnect_seconds": sa.Column("recovery_disconnect_seconds", sa.Integer(), nullable=True),
    "recovery_initial_delay_minutes": sa.Column("recovery_initial_delay_minutes", sa.Integer(), nullable=True),
    "recovery_followup_hours": sa.Column("recovery_followup_hours", sa.Integer(), nullable=True),
    "recovery_max_followups": sa.Column("recovery_max_followups", sa.Integer(), nullable=True),
    "recovery_auto_reply": sa.Column("recovery_auto_reply", sa.Boolean(), nullable=False, server_default=sa.true()),
    "recovery_auto_callback": sa.Column("recovery_auto_callback", sa.Boolean(), nullable=False, server_default=sa.true()),
    "recovery_business_hours_only": sa.Column("recovery_business_hours_only", sa.Boolean(), nullable=False, server_default=sa.true()),
    "recovery_require_approval": sa.Column("recovery_require_approval", sa.Boolean(), nullable=False, server_default=sa.false()),
    "recovery_mention_source": sa.Column("recovery_mention_source", sa.Boolean(), nullable=False, server_default=sa.true()),
}

CALL_COLUMNS = {
    "outcome_class": sa.Column("outcome_class", sa.String(length=30), nullable=True),
}

LEAD_COLUMNS = {
    "attention_reason": sa.Column("attention_reason", sa.String(length=40), nullable=True),
}


def _inspector():
    # Earlier migrations in the same run reflect these tables too, and the cached
    # result is what a later step would otherwise see. Clearing it means every
    # check below reads the schema as it actually stands right now.
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return inspector


def _existing(table: str) -> set[str]:
    return {c["name"] for c in _inspector().get_columns(table)}


def _tables() -> set[str]:
    return set(_inspector().get_table_names())


def _add(table: str, columns: dict) -> None:
    # A database built by the old create_all() may already carry these, so add
    # only what is missing (see app/db.py for how baselines are stamped).
    have = _existing(table)
    missing = [c for name, c in columns.items() if name not in have]
    if not missing:
        return
    with op.batch_alter_table(table) as batch:
        for column in missing:
            batch.add_column(column)


def upgrade() -> None:
    _add("campaigns", CAMPAIGN_COLUMNS)
    _add("calls", CALL_COLUMNS)
    _add("leads", LEAD_COLUMNS)

    have = _tables()

    if "recovery_workflows" not in have:
        op.create_table(
            "recovery_workflows",
            sa.Column("id", sa.String(length=40), primary_key=True),
            sa.Column("tenant_id", sa.String(length=40), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("lead_id", sa.String(length=40), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
            sa.Column("campaign_id", sa.String(length=40), nullable=True),
            sa.Column("call_id", sa.String(length=40), nullable=False),
            sa.Column("status", sa.String(length=30), nullable=False, server_default="pending_email"),
            sa.Column("trigger_reason", sa.String(length=40), nullable=False, server_default="immediate_disconnect"),
            sa.Column("disconnect_seconds", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("sequence_number", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("initial_email_sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("followup_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_followup_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_reply_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("reply_intent", sa.String(length=40), nullable=True),
            sa.Column("reply_confidence", sa.Float(), nullable=False, server_default="0"),
            sa.Column("reply_summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("callback_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("callback_timezone", sa.String(length=64), nullable=True),
            sa.Column("callback_call_id", sa.String(length=40), nullable=True),
            sa.Column("handover_reason", sa.String(length=40), nullable=True),
            sa.Column("paused", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("last_error", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            # One workflow per call: this is what makes a duplicate provider
            # webhook harmless instead of emailing the prospect twice.
            sa.UniqueConstraint("call_id", name="uq_recovery_call"),
        )
        op.create_index("ix_recovery_workflows_tenant_id", "recovery_workflows", ["tenant_id"])
        op.create_index("ix_recovery_workflows_lead_id", "recovery_workflows", ["lead_id"])
        op.create_index("ix_recovery_workflows_campaign_id", "recovery_workflows", ["campaign_id"])
        op.create_index("ix_recovery_workflows_call_id", "recovery_workflows", ["call_id"])
        op.create_index("ix_recovery_workflows_status", "recovery_workflows", ["status"])
        op.create_index("ix_recovery_workflows_next_followup_at", "recovery_workflows", ["next_followup_at"])
        op.create_index("ix_recovery_workflows_created_at", "recovery_workflows", ["created_at"])

    if "email_messages" not in have:
        op.create_table(
            "email_messages",
            sa.Column("id", sa.String(length=40), primary_key=True),
            sa.Column("tenant_id", sa.String(length=40), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("lead_id", sa.String(length=40), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=True),
            sa.Column("campaign_id", sa.String(length=40), nullable=True),
            sa.Column("workflow_id", sa.String(length=40), nullable=True),
            sa.Column("direction", sa.String(length=10), nullable=False, server_default="outbound"),
            sa.Column("message_type", sa.String(length=30), nullable=False, server_default="recovery_initial"),
            sa.Column("followup_number", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("authored_by", sa.String(length=10), nullable=False, server_default="ai"),
            sa.Column("from_email", sa.String(length=320), nullable=False, server_default=""),
            sa.Column("to_email", sa.String(length=320), nullable=False, server_default=""),
            sa.Column("subject", sa.String(length=500), nullable=False, server_default=""),
            sa.Column("body_text", sa.Text(), nullable=False, server_default=""),
            sa.Column("provider_message_id", sa.String(length=200), nullable=True),
            sa.Column("message_id", sa.String(length=300), nullable=True),
            sa.Column("in_reply_to", sa.String(length=300), nullable=True),
            sa.Column("thread_root_id", sa.String(length=300), nullable=True),
            sa.Column("delivery_status", sa.String(length=20), nullable=False, server_default="queued"),
            sa.Column("idempotency_key", sa.String(length=120), nullable=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("received_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("meta", sa.JSON(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            # Retrying a send reuses the row instead of emailing the prospect again.
            sa.UniqueConstraint("tenant_id", "idempotency_key", name="uq_email_idempotency"),
        )
        op.create_index("ix_email_messages_tenant_id", "email_messages", ["tenant_id"])
        op.create_index("ix_email_messages_lead_id", "email_messages", ["lead_id"])
        op.create_index("ix_email_messages_workflow_id", "email_messages", ["workflow_id"])
        op.create_index("ix_email_messages_provider_message_id", "email_messages", ["provider_message_id"])
        op.create_index("ix_email_messages_message_id", "email_messages", ["message_id"])
        op.create_index("ix_email_messages_thread_root_id", "email_messages", ["thread_root_id"])
        op.create_index("ix_email_messages_delivery_status", "email_messages", ["delivery_status"])
        op.create_index("ix_email_messages_next_attempt_at", "email_messages", ["next_attempt_at"])
        op.create_index("ix_email_messages_created_at", "email_messages", ["created_at"])

    if "email_reply_analyses" not in have:
        op.create_table(
            "email_reply_analyses",
            sa.Column("id", sa.String(length=40), primary_key=True),
            sa.Column("tenant_id", sa.String(length=40), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("email_message_id", sa.String(length=40), nullable=False),
            sa.Column("workflow_id", sa.String(length=40), nullable=True),
            sa.Column("intent", sa.String(length=40), nullable=False, server_default="UNCLEAR"),
            sa.Column("sentiment", sa.String(length=20), nullable=False, server_default="neutral"),
            sa.Column("confidence", sa.Float(), nullable=False, server_default="0"),
            sa.Column("interested", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("callback_requested", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("requested_datetime_text", sa.String(length=200), nullable=False, server_default=""),
            sa.Column("resolved_callback_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("timezone", sa.String(length=64), nullable=True),
            sa.Column("requires_human", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("is_auto_reply", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("return_date", sa.DateTime(timezone=True), nullable=True),
            sa.Column("summary", sa.Text(), nullable=False, server_default=""),
            sa.Column("questions", sa.JSON(), nullable=False, server_default="[]"),
            sa.Column("raw_output", sa.JSON(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("email_message_id", name="uq_reply_analysis_message"),
        )
        op.create_index("ix_email_reply_analyses_tenant_id", "email_reply_analyses", ["tenant_id"])
        op.create_index("ix_email_reply_analyses_email_message_id", "email_reply_analyses", ["email_message_id"])
        op.create_index("ix_email_reply_analyses_workflow_id", "email_reply_analyses", ["workflow_id"])
        op.create_index("ix_email_reply_analyses_intent", "email_reply_analyses", ["intent"])

    if "email_suppressions" not in have:
        op.create_table(
            "email_suppressions",
            sa.Column("id", sa.String(length=40), primary_key=True),
            sa.Column("tenant_id", sa.String(length=40), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("email", sa.String(length=320), nullable=False),
            sa.Column("reason", sa.String(length=30), nullable=False, server_default="unsubscribe"),
            sa.Column("source_message_id", sa.String(length=40), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("tenant_id", "email", name="uq_suppression_tenant_email"),
        )
        op.create_index("ix_email_suppressions_tenant_id", "email_suppressions", ["tenant_id"])
        op.create_index("ix_email_suppressions_email", "email_suppressions", ["email"])


def downgrade() -> None:
    for table in ("email_suppressions", "email_reply_analyses", "email_messages", "recovery_workflows"):
        if table in _tables():
            op.drop_table(table)
    for table, columns in (("leads", LEAD_COLUMNS), ("calls", CALL_COLUMNS), ("campaigns", CAMPAIGN_COLUMNS)):
        have = _existing(table)
        with op.batch_alter_table(table) as batch:
            for name in columns:
                if name in have:
                    batch.drop_column(name)
