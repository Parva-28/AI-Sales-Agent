"""durable background jobs, chunked discovery and shared rate counters

Three tables' worth of the same idea: state that used to live in one process now
lives in the database, so work survives a host that stops the process when the
response is sent.

Revision ID: 0013_durable_jobs
Revises: 0012_email_approval
Created: 2026-09-24 21:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0013_durable_jobs'
down_revision: Union[str, None] = '0012_email_approval'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

RUN_COLUMNS = (
    ("phase", sa.Column("phase", sa.String(length=20), nullable=False, server_default="fetching")),
    ("cursor", sa.Column("cursor", sa.JSON(), nullable=True)),
    ("staged", sa.Column("staged", sa.JSON(), nullable=True)),
    ("lease_until", sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True)),
    ("attempts", sa.Column("attempts", sa.Integer(), nullable=False, server_default="0")),
)


def _tables() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return set(inspector.get_table_names())


def _columns(table: str) -> set[str]:
    # A fresh inspector every call: a database stamped at the baseline may
    # already carry the column (see app/db.py).
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {c["name"] for c in inspector.get_columns(table)}


def _indexes(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    inspector.info_cache.clear()
    return {i["name"] for i in inspector.get_indexes(table)}


def upgrade() -> None:
    if "background_jobs" not in _tables():
        op.create_table(
            "background_jobs",
            sa.Column("id", sa.String(length=40), primary_key=True),
            sa.Column("tenant_id", sa.String(length=40), nullable=True),
            sa.Column("kind", sa.String(length=40), nullable=False),
            sa.Column("key", sa.String(length=120), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            # Enqueueing the same work twice must be one row, not two sends.
            sa.UniqueConstraint("kind", "key", name="uq_background_job_kind_key"),
        )
        op.create_index("ix_background_jobs_tenant_id", "background_jobs", ["tenant_id"])
        op.create_index("ix_background_jobs_kind", "background_jobs", ["kind"])
        op.create_index("ix_background_jobs_status", "background_jobs", ["status"])
        op.create_index("ix_background_jobs_next_attempt_at", "background_jobs", ["next_attempt_at"])
        op.create_index("ix_background_jobs_created_at", "background_jobs", ["created_at"])

    if "rate_counters" not in _tables():
        op.create_table(
            "rate_counters",
            sa.Column("id", sa.String(length=40), primary_key=True),
            sa.Column("bucket", sa.String(length=200), nullable=False),
            sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
            sa.Column("count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("bucket", "window_start", name="uq_rate_counter_window"),
        )
        op.create_index("ix_rate_counters_bucket", "rate_counters", ["bucket"])
        op.create_index("ix_rate_counters_window_start", "rate_counters", ["window_start"])
        op.create_index("ix_rate_counters_created_at", "rate_counters", ["created_at"])

    for name, column in RUN_COLUMNS:
        if name not in _columns("discovery_runs"):
            with op.batch_alter_table("discovery_runs") as batch:
                batch.add_column(column)
    if "ix_discovery_runs_lease_until" not in _indexes("discovery_runs"):
        op.create_index("ix_discovery_runs_lease_until", "discovery_runs", ["lease_until"])

    # Runs left mid-flight by an older build have no phase and no lease. Marking
    # them failed is honest: their in-memory progress is gone and nothing can
    # resume them, so leaving them "running" would block that tenant forever.
    op.execute(sa.text(
        "UPDATE discovery_runs SET status = 'failed', "
        "error = COALESCE(error, 'Interrupted by a deploy before resumable runs existed') "
        "WHERE status = 'running'"))


def downgrade() -> None:
    if "ix_discovery_runs_lease_until" in _indexes("discovery_runs"):
        op.drop_index("ix_discovery_runs_lease_until", table_name="discovery_runs")
    for name, _ in reversed(RUN_COLUMNS):
        if name in _columns("discovery_runs"):
            with op.batch_alter_table("discovery_runs") as batch:
                batch.drop_column(name)
    for table in ("rate_counters", "background_jobs"):
        if table in _tables():
            op.drop_table(table)
