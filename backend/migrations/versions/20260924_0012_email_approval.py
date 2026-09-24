"""human approval queue for AI-written emails

Adds the review state to `email_messages` rather than a second table: the queue
row and the draft are the same thing, so an approved draft is sent by the outbox
that already exists instead of a parallel send path that could double-email a
prospect.

Revision ID: 0012_email_approval
Revises: 0011_merge_heads
Created: 2026-09-24 14:10:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0012_email_approval'
down_revision: Union[str, None] = '0011_merge_heads'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = (
    # not_required | pending | approved | rejected. Anything other than
    # not_required/approved is invisible to the outbox, so a draft awaiting a
    # person cannot leave by any path.
    ("approval_status", sa.Column("approval_status", sa.String(length=20),
                                  nullable=False, server_default="not_required")),
    ("approved_by_user_id", sa.Column("approved_by_user_id", sa.String(length=40), nullable=True)),
    ("approved_at", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True)),
    ("review_note", sa.Column("review_note", sa.String(length=300),
                              nullable=False, server_default="")),
    # Set when the AI answered a prospect's question from stored knowledge, so a
    # reviewer can see what it leaned on without re-running the model.
    ("answer_sources", sa.Column("answer_sources", sa.JSON(), nullable=True)),
)


def _existing() -> set[str]:
    # A fresh inspector every call: a database stamped at the baseline may already
    # carry the column (see app/db.py).
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {c["name"] for c in inspector.get_columns("email_messages")}


def _indexes() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {i["name"] for i in inspector.get_indexes("email_messages")}


def upgrade() -> None:
    for name, column in COLUMNS:
        if name not in _existing():
            with op.batch_alter_table("email_messages") as batch:
                batch.add_column(column)
    # The approval queue lists by this column across every workflow in a tenant.
    if "ix_email_messages_approval_status" not in _indexes():
        op.create_index("ix_email_messages_approval_status", "email_messages", ["approval_status"])


def downgrade() -> None:
    if "ix_email_messages_approval_status" in _indexes():
        op.drop_index("ix_email_messages_approval_status", table_name="email_messages")
    for name, _ in reversed(COLUMNS):
        if name in _existing():
            with op.batch_alter_table("email_messages") as batch:
                batch.drop_column(name)
