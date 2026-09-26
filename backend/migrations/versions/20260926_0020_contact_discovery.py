"""contact discovery: per-contact evidence, job outcome and activity, public lookup cache

Revision ID: 0020_contact_discovery
Revises: 0019_missed_call_followup
Created: 2026-09-26 18:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0020_contact_discovery'
down_revision: Union[str, Sequence[str], None] = '0019_missed_call_followup'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


JOB_COLUMNS = (
    ("original_missing", sa.JSON()),
    ("outcome", sa.String(length=40)),
    ("events", sa.JSON()),
    ("website", sa.String(length=500)),
    ("website_source", sa.String(length=40)),
    ("website_candidates", sa.JSON()),
    ("flags", sa.JSON()),
    ("finished_at", sa.DateTime(timezone=True)),
)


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
    existing = _columns("enrichment_jobs")
    with op.batch_alter_table("enrichment_jobs") as batch:
        for name, type_ in JOB_COLUMNS:
            if name not in existing:
                batch.add_column(sa.Column(name, type_, nullable=True))

    if "discovered_contacts" not in _tables():
        op.create_table(
            "discovered_contacts",
            sa.Column("id", sa.String(length=40), nullable=False),
            sa.Column("tenant_id", sa.String(length=40), nullable=False),
            sa.Column("lead_id", sa.String(length=40), nullable=False),
            sa.Column("job_id", sa.String(length=40), nullable=True),
            sa.Column("kind", sa.String(length=10), nullable=False),
            sa.Column("value", sa.String(length=320), nullable=False),
            sa.Column("display_value", sa.String(length=120), nullable=False, server_default=""),
            sa.Column("scope", sa.String(length=20), nullable=False, server_default="company"),
            sa.Column("person_name", sa.String(length=200), nullable=True),
            sa.Column("role", sa.String(length=60), nullable=True),
            sa.Column("method", sa.String(length=30), nullable=False),
            sa.Column("provider", sa.String(length=40), nullable=False),
            sa.Column("source_url", sa.String(length=1000), nullable=True),
            sa.Column("evidence", sa.JSON(), nullable=False),
            sa.Column("confidence", sa.String(length=10), nullable=False, server_default="medium"),
            sa.Column("verification_status", sa.String(length=40), nullable=False, server_default="not_verified"),
            sa.Column("verification_note", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="candidate"),
            sa.Column("review_reason", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("found_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("tenant_id", "lead_id", "kind", "value", name="uq_discovered_contact"),
        )
        op.create_index("ix_discovered_contacts_tenant_id", "discovered_contacts", ["tenant_id"])
        op.create_index("ix_discovered_contacts_lead_id", "discovered_contacts", ["lead_id"])
        op.create_index("ix_discovered_contacts_status", "discovered_contacts", ["status"])

    if "enrichment_cache" not in _tables():
        op.create_table(
            "enrichment_cache",
            sa.Column("key", sa.String(length=300), nullable=False),
            sa.Column("payload", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("key"),
        )
        op.create_index("ix_enrichment_cache_expires_at", "enrichment_cache", ["expires_at"])


def downgrade() -> None:
    tables = _tables()
    if "enrichment_cache" in tables:
        op.drop_table("enrichment_cache")
    if "discovered_contacts" in tables:
        op.drop_table("discovered_contacts")
    existing = _columns("enrichment_jobs")
    with op.batch_alter_table("enrichment_jobs") as batch:
        for name, _ in reversed(JOB_COLUMNS):
            if name in existing:
                batch.drop_column(name)
