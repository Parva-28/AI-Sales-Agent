"""
ORM models — the platform's persistent data. Every tenant-owned row carries
tenant_id and every query in the routers is scoped by it.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, true
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UTCDateTime(TypeDecorator):
    """Always stores UTC and always returns timezone-aware datetimes.

    SQLite drops tzinfo even for DateTime(timezone=True), which makes aware/naive
    comparisons blow up; Postgres keeps it. This type behaves the same on both.
    """

    impl = DateTime
    cache_ok = True

    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(DateTime(timezone=dialect.name != "sqlite"))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        value = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        return value.replace(tzinfo=None) if dialect.name == "sqlite" else value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:16]}"


# ───────────────────────────── Tenancy & users ─────────────────────────────

class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("ten"))
    name: Mapped[str] = mapped_column(String(200))
    account_type: Mapped[str] = mapped_column(String(20), default="business")  # individual | business
    plan: Mapped[str] = mapped_column(String(40), default="trial")  # trial | starter | growth | enterprise
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | suspended
    trial_ends_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # Which products the tenant subscribed to (journey step 4)
    lead_gen_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    calling_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # Journey step 8: automatic re-scans. A new workspace starts with them off, so leads
    # are searched for only when someone presses Run discovery until they switch this on
    # (Discover page). Existing workspaces keep their own setting.
    continuous_discovery: Mapped[bool] = mapped_column(Boolean, default=False)
    lead_quota: Mapped[int] = mapped_column(Integer, default=100)
    voice_minutes_quota: Mapped[int] = mapped_column(Integer, default=30)
    # Calling infrastructure (journey step 5): platform Twilio or the tenant's own
    telephony_mode: Mapped[str] = mapped_column(String(20), default="platform")  # platform | own
    twilio_account_sid_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    twilio_auth_token_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    twilio_from_number: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # Where a prospect who asks for a person is transferred to, live, mid-call.
    # Empty means the agent promises a follow-up instead of putting them through.
    handoff_number: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # Who answers that number, as the agent says it ("putting you through to Parva").
    handoff_name: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    # Whether that person is taking transfers right now. Off means the agent promises
    # a call back instead, so nobody is put through to a phone nobody will answer.
    handoff_available: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    # When transfers are taken: {"start": "09:00", "end": "18:00", "timezone": "Asia/Kolkata",
    # "weekdaysOnly": false}. NULL means at any hour while available is on.
    handoff_hours: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    # Booking link texted to a prospect who asks for a person. NULL means the
    # platform default from settings, so changing the default moves everyone who
    # never set their own value.
    calendly_event_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    booking_followup_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    booking_max_followups: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    # How this workspace weighs intent, fit, urgency and freshness in a lead's score.
    # Empty means the platform defaults in services/scoring.py.
    scoring_weights: Mapped[Optional[dict[str, float]]] = mapped_column(JSON, nullable=True)
    # Integrations: outbound signed webhooks, HubSpot CRM, inbound API key
    webhook_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    webhook_secret_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hubspot_token_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    api_key_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    api_key_prefix: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("usr"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20), default="owner")  # owner | member | platform_admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    signup_ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


# ───────────────────────────── Business understanding ─────────────────────────────

class BusinessProfile(Base):
    __tablename__ = "business_profiles"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("biz"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), unique=True, index=True)
    company_name: Mapped[str] = mapped_column(String(200), default="")
    website: Mapped[str] = mapped_column(String(500), default="")
    industry: Mapped[str] = mapped_column(String(200), default="")
    location: Mapped[str] = mapped_column(String(200), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    services: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)  # [{name, description, keywords}]
    value_propositions: Mapped[list[str]] = mapped_column(JSON, default=list)
    icp: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    faqs: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list)  # [{question, answer}]
    search_queries: Mapped[list[str]] = mapped_column(JSON, default=list)
    # Journey step 3: where this business's buyers post, chosen by the AI for this
    # offering. {"sources": [{id, reason}], "sites": [{domain, reason}], "plannedAt": iso}
    buyer_channels: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    source_documents: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    raw_context: Mapped[str] = mapped_column(Text, default="")
    # Journey step 6: suitability for AI selling
    validation_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|approved|rejected|needs_review
    validation_reason: Mapped[str] = mapped_column(Text, default="")
    validation_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    analyzed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


# ───────────────────────────── Discovery & leads ─────────────────────────────

class DiscoveryRun(Base):
    __tablename__ = "discovery_runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("run"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    trigger: Mapped[str] = mapped_column(String(20), default="manual")  # manual | scheduled | onboarding
    status: Mapped[str] = mapped_column(String(20), default="running")  # running | completed | failed
    criteria: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    sources: Mapped[list[str]] = mapped_column(JSON, default=list)
    source_stats: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)  # {source: {fetched, errors}}
    records_scanned: Mapped[int] = mapped_column(Integer, default=0)
    relevant_found: Mapped[int] = mapped_column(Integer, default=0)
    leads_created: Mapped[int] = mapped_column(Integer, default=0)
    duplicates_skipped: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)

    # A run is executed in bounded chunks so it survives a host that stops a
    # process at a fixed deadline. `phase` says what the next chunk should do,
    # `cursor` how far that phase has got, and `staged` carries the work in
    # progress between chunks — fetched posts, then qualified ones.
    # fetching | qualifying | finalising  (only while status == "running")
    phase: Mapped[str] = mapped_column(String(20), default="fetching")
    cursor: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    staged: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # Claimed the same way a delivery is: an expired lease means the worker died
    # and the run may be picked up again rather than sitting in "running" forever.
    lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (UniqueConstraint("tenant_id", "dedupe_key", name="uq_lead_tenant_dedupe"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("lead"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    origin: Mapped[str] = mapped_column(String(20), default="discovered")  # discovered | imported | manual | crm
    discovery_run_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(300))

    prospect_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    company_website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    company_industry: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    company_size: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    timezone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    preferred_language: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # Source transparency
    source_platform: Mapped[str] = mapped_column(String(100), default="")
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    source_posted_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    requirement_title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    requirement_text: Mapped[str] = mapped_column(Text, default="")
    evidence_snippets: Mapped[list[str]] = mapped_column(JSON, default=list)
    # field name -> where the value came from ("source_post", "company_website:<url>", "csv_import", "user")
    field_sources: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)

    # AI qualification (each dimension 0-100; total is the weighted average)
    fit_intent: Mapped[int] = mapped_column(Integer, default=0)
    fit_icp: Mapped[int] = mapped_column(Integer, default=0)
    fit_urgency: Mapped[int] = mapped_column(Integer, default=0)
    fit_freshness: Mapped[int] = mapped_column(Integer, default=0)
    fit_total: Mapped[int] = mapped_column(Integer, default=0, index=True)
    fit_label: Mapped[str] = mapped_column(String(50), default="")
    fit_reasoning: Mapped[str] = mapped_column(Text, default="")
    data_confidence: Mapped[str] = mapped_column(String(10), default="medium")
    recommended_approach: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    # Funding, hiring, technology-stack and competitor signals, written by the same
    # AI pass that produces recommended_approach. Reassign, never mutate in place.
    market_intelligence: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    enriched_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)

    # Lifecycle
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    # new | reviewed | in_campaign | contacted | callback | interested | not_interested | handed_off | do_not_call
    interest_score: Mapped[int] = mapped_column(Integer, default=0)
    is_hot: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    assigned_user_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    # Set alongside status="handed_off" so the workspace can say *why* it is back
    # with a person. negative_response | no_response_after_recovery | email_bounced
    # | ai_low_confidence | prospect_requested_human | complex_question | manual_review
    attention_reason: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


# ───────────────────────────── Campaigns & calls ─────────────────────────────

class LeadSegment(Base):
    __tablename__ = "lead_segments"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("seg"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    filters: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class EnrichmentJob(Base):
    __tablename__ = "enrichment_jobs"
    __table_args__ = (UniqueConstraint("tenant_id", "lead_id", name="uq_enrichment_lead"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("enr"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[str] = mapped_column(String(500), default="Waiting to read the public company website.")
    next_attempt_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
    # Contact discovery (migration 0020). Which contact fields the lead lacked when
    # it was first queued, what the latest run concluded (services/contact_discovery.py
    # OUTCOMES), the steps it actually took, and which website it read and why.
    original_missing: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    outcome: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    events: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    # lead | user | email_domain | web_search | company_directory
    website_source: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    # Sites that could each be the company, when none could be told apart.
    website_candidates: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    # What the run noticed along the way: js_rendered, website_blocked, hunter_not_configured,
    # hunter_quota_exhausted, hunter_error, protected_emails, website_unreadable.
    flags: Mapped[Optional[list[str]]] = mapped_column(JSON, nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)


class DiscoveredContact(Base):
    """One email or phone found for a lead after it was generated, with its evidence.

    Kept whether or not it was written to the lead: `status` says which. A value
    found by several scrapers or providers is one row with several evidence
    entries, so agreement between sources never looks like a second contact.
    """

    __tablename__ = "discovered_contacts"
    __table_args__ = (UniqueConstraint("tenant_id", "lead_id", "kind", "value", name="uq_discovered_contact"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("dct"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    job_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    kind: Mapped[str] = mapped_column(String(10))  # email | phone
    value: Mapped[str] = mapped_column(String(320))  # lower-case email, or +E.164 phone
    display_value: Mapped[str] = mapped_column(String(120), default="")  # as the page printed it
    scope: Mapped[str] = mapped_column(String(20), default="company")  # company | person
    person_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)  # sales, support, ...
    method: Mapped[str] = mapped_column(String(30))  # website_scraping | provider_api
    provider: Mapped[str] = mapped_column(String(40))  # website_contact_scraper | hunter
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    # [{provider, method, sourceUrl, pageKind, extraction, snippet, at}]
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    confidence: Mapped[str] = mapped_column(String(10), default="medium")  # high | medium | low
    # not_verified | format_checked | provider_reported_valid | provider_reported_accept_all
    verification_status: Mapped[str] = mapped_column(String(40), default="not_verified")
    verification_note: Mapped[str] = mapped_column(String(300), default="")
    # applied (written to the lead) | alternate (another good contact) |
    # candidate (needs review) | dismissed (a person rejected it)
    status: Mapped[str] = mapped_column(String(20), default="candidate", index=True)
    review_reason: Mapped[str] = mapped_column(String(300), default="")
    found_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class EnrichmentCache(Base):
    """Public lookups reused across leads: a site's scrape, a search, a Hunter answer.

    Not tenant data. It holds only what a public website or a platform-level
    provider returned, so the same company in two leads is read once and a
    provider credit is not spent twice on the same question.
    """

    __tablename__ = "enrichment_cache"

    key: Mapped[str] = mapped_column(String(300), primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("cmp"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    mode: Mapped[str] = mapped_column(String(30), default="calling_only")  # calling_only | leads_and_calling
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft|scheduled|running|paused|completed
    language: Mapped[str] = mapped_column(String(10), default="en")
    agent_name: Mapped[str] = mapped_column(String(60), default="Rizzon")
    objective: Mapped[str] = mapped_column(Text, default="")
    qualifying_questions: Mapped[list[str]] = mapped_column(JSON, default=list)
    # Scheduling (journey step 10)
    start_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    window_start: Mapped[str] = mapped_column(String(5), default="09:00")
    window_end: Mapped[str] = mapped_column(String(5), default="18:00")
    respect_lead_timezone: Mapped[bool] = mapped_column(Boolean, default=True)
    default_timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    # Retry / callback / voicemail (journey step 11)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    retry_interval_minutes: Mapped[int] = mapped_column(Integer, default=120)
    voicemail_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    voicemail_message: Mapped[str] = mapped_column(Text, default="")
    # Repeat (journey step 12)
    recurrence: Mapped[str] = mapped_column(String(10), default="none")  # none | daily | weekly | monthly
    next_run_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    run_count: Mapped[int] = mapped_column(Integer, default=0)
    # For leads_and_calling: auto-enroll newly discovered leads above this fit score
    auto_enroll_min_fit: Mapped[int] = mapped_column(Integer, default=75)
    # Call-drop recovery. NULL means "use the platform default" so changing the
    # default moves every campaign that never set its own value.
    recovery_enabled: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    recovery_disconnect_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    recovery_initial_delay_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    recovery_followup_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    recovery_max_followups: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    recovery_auto_reply: Mapped[bool] = mapped_column(Boolean, default=True)
    recovery_auto_callback: Mapped[bool] = mapped_column(Boolean, default=True)
    recovery_business_hours_only: Mapped[bool] = mapped_column(Boolean, default=True)
    recovery_require_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    recovery_mention_source: Mapped[bool] = mapped_column(Boolean, default=True)
    # Regions this campaign calls into, e.g. ["Gujarat", "Maharashtra"]. Empty means
    # anywhere. A lead known to be elsewhere is not enrolled; an unknown one is.
    target_regions: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_by: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class CampaignLead(Base):
    __tablename__ = "campaign_leads"
    __table_args__ = (UniqueConstraint("campaign_id", "lead_id", name="uq_campaign_lead"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("cl"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    # pending | calling | no_answer | busy | failed | voicemail | callback_scheduled | completed
    # | interested | not_interested | handed_off | skipped
    outcome: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    next_attempt_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    callback_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_call_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    skip_reason: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)


class Call(Base):
    __tablename__ = "calls"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("call"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[Optional[str]] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"), nullable=True, index=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    campaign_lead_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    direction: Mapped[str] = mapped_column(String(10), default="outbound")  # outbound | inbound
    channel: Mapped[str] = mapped_column(String(10), default="phone")  # phone | web
    provider_call_sid: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    to_number: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    from_number: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    # queued | ringing | in_progress | completed | no_answer | busy | failed | voicemail | canceled
    answered_by: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    # The language the agent is speaking now. It starts as the one chosen when the call
    # was placed and follows the prospect if they change language (language_switch.py).
    language: Mapped[str] = mapped_column(String(10), default="en")
    # {initial, reason, since, turn, pending, events}: see services/language_switch.py.
    language_state: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, default=dict)
    started_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    recording_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    transcript: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)  # [{speaker, text, at}]
    turn_count: Mapped[int] = mapped_column(Integer, default=0)
    # Post-call AI insights
    analyzed: Mapped[bool] = mapped_column(Boolean, default=False)
    summary: Mapped[str] = mapped_column(Text, default="")
    sentiment: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    interest_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # hot|warm|cold|not_interested
    interest_score: Mapped[int] = mapped_column(Integer, default=0)
    qualification: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    objections: Mapped[list[str]] = mapped_column(JSON, default=list)
    questions_asked: Mapped[list[str]] = mapped_column(JSON, default=list)
    next_best_action: Mapped[str] = mapped_column(Text, default="")
    next_best_action_reason: Mapped[str] = mapped_column(Text, default="")
    follow_up_email: Mapped[str] = mapped_column(Text, default="")
    # Last intent the live agent detected: continue|interested|callback|not_interested|do_not_call|handoff|end
    agent_outcome: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    silence_count: Mapped[int] = mapped_column(Integer, default=0)
    callback_requested_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # A meeting the prospect agreed to on the call, at the time they chose (UTC). Unlike a
    # callback, nothing re-dials for it: the client's team runs the meeting.
    meeting_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    # Retrying a call placed outside a campaign. Campaign calls are retried through
    # CampaignLead instead, which already tracks attempts against the campaign's rules.
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    retry_cancelled: Mapped[bool] = mapped_column(Boolean, default=False)
    voicemail_left: Mapped[bool] = mapped_column(Boolean, default=False)
    # Set on the follow-up call placed because a texted booking link was not used,
    # so the agent opens with that context rather than as a cold call.
    booking_invite_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    # A live transfer to a person (services/handoff.py). One attempt per call:
    # ringing | connected | declined | not_answered | busy | failed. Still "ringing"
    # on an ended call means the call ended during the transfer.
    transfer_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    transferred_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # Where the call is in the campaign's qualifying questions: {"next", "asked", "tries", "skipped"}.
    # `asked` is the index of the question the agent put last, `tries` how often it has been put
    # without a satisfactory answer, and `skipped` the questions given up on after QUESTION_TRIES.
    question_state: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True, default=dict)
    # Normalised outcome across providers, decided once the call ends. `status`
    # stays exactly as the provider reported it; this is what the product reasons
    # about. no_answer | busy | voicemail | immediate_disconnect | conversation
    # | technical_failure | canceled
    outcome_class: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    # What the attempt achieved with the person, separate from the provider's status:
    # conversation | busy | unreachable | no_answer | voicemail | ended_before_conversation
    # | conversation_interrupted | callback_requested | invalid_number | technical_failure
    # | not_interested. See services/followup.py.
    contact_outcome: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    # Why this call was placed when it was not a routine attempt: "callback" for a time
    # the prospect asked for. Callbacks do not count towards the daily attempt limit.
    dial_purpose: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)


# ───────────────────────────── Platform ─────────────────────────────

class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("ntf"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text, default="")
    link: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("aud"))
    tenant_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    actor_user_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    actor_email: Mapped[str] = mapped_column(String(255), default="system")
    action: Mapped[str] = mapped_column(String(100), index=True)
    target_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    target_id: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)


class UsageRecord(Base):
    __tablename__ = "usage_records"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("use"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(30), index=True)  # voice_seconds | ai_request | discovery_run | lead_created
    quantity: Mapped[float] = mapped_column(Float, default=1)
    ref_id: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)


class FraudFlag(Base):
    __tablename__ = "fraud_flags"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("frd"))
    tenant_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    user_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    rule: Mapped[str] = mapped_column(String(60))
    severity: Mapped[str] = mapped_column(String(10), default="medium")  # low | medium | high
    detail: Mapped[str] = mapped_column(Text, default="")
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)


class DoNotCall(Base):
    __tablename__ = "do_not_call"
    __table_args__ = (UniqueConstraint("tenant_id", "phone", name="uq_dnc_tenant_phone"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("dnc"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    phone: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


# ───────────────────────── Talent marketplace (individual ↔ company) ─────────────────────────


class TalentProfile(Base):
    """An individual's open-to-work profile. Visible to companies only once published."""

    __tablename__ = "talent_profiles"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("tal"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), unique=True, index=True)
    headline: Mapped[str] = mapped_column(String(200), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[list[str]] = mapped_column(JSON, default=list)
    role_titles: Mapped[list[str]] = mapped_column(JSON, default=list)
    years_experience: Mapped[int] = mapped_column(Integer, default=0)
    seniority: Mapped[str] = mapped_column(String(30), default="")  # junior | mid | senior | lead
    engagement: Mapped[list[str]] = mapped_column(JSON, default=list)  # full_time | part_time | contract | freelance
    availability: Mapped[str] = mapped_column(String(20), default="open")  # available | open | unavailable
    hours_per_week: Mapped[int] = mapped_column(Integer, default=0)
    notice_period: Mapped[str] = mapped_column(String(60), default="")
    rate_expectation: Mapped[str] = mapped_column(String(120), default="")
    locations: Mapped[list[str]] = mapped_column(JSON, default=list)
    remote_ok: Mapped[bool] = mapped_column(Boolean, default=True)
    languages: Mapped[list[str]] = mapped_column(JSON, default=list)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    portfolio_url: Mapped[str] = mapped_column(String(500), default="")
    agent_name: Mapped[str] = mapped_column(String(60), default="Ava")
    # Extract of the CV/profile the AI analysed — the only extra facts the agent may use.
    resume_context: Mapped[str] = mapped_column(Text, default="")
    # Opt-in: nothing is shown to companies until the person publishes.
    published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class Match(Base):
    """A company's interest in one person for one role — the object both sides work from."""

    __tablename__ = "matches"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("mat"))
    company_tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    talent_tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[str] = mapped_column(String(20), default="company")  # company | talent
    role_title: Mapped[str] = mapped_column(String(200), default="")
    role_description: Mapped[str] = mapped_column(Text, default="")
    fit_total: Mapped[int] = mapped_column(Integer, default=0, index=True)
    fit_skills: Mapped[int] = mapped_column(Integer, default=0)
    fit_experience: Mapped[int] = mapped_column(Integer, default=0)
    fit_availability: Mapped[int] = mapped_column(Integer, default=0)
    fit_reasoning: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[list[str]] = mapped_column(JSON, default=list)
    gaps: Mapped[list[str]] = mapped_column(JSON, default=list)
    # new | agent_talked | meeting_proposed | meeting_confirmed | declined | closed
    status: Mapped[str] = mapped_column(String(30), default="new", index=True)
    company_interest: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # high|medium|low|none
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class AgentSession(Base):
    """A company person talking to an individual's AI agent about a role."""

    __tablename__ = "agent_sessions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("ags"))
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    company_tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    talent_tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    started_by_user_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en")
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress | completed
    transcript: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    turn_count: Mapped[int] = mapped_column(Integer, default=0)
    outcome: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    questions_asked: Mapped[list[str]] = mapped_column(JSON, default=list)
    open_points: Mapped[list[str]] = mapped_column(JSON, default=list)
    next_step: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)


class Meeting(Base):
    """A real meeting between the company and the person, with a join link."""

    __tablename__ = "meetings"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("mtg"))
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"), index=True)
    company_tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    talent_tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    proposed_by: Mapped[str] = mapped_column(String(20), default="company")  # company | talent
    title: Mapped[str] = mapped_column(String(200), default="")
    agenda: Mapped[str] = mapped_column(Text, default="")
    start_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=30)
    timezone: Mapped[str] = mapped_column(String(64), default="UTC")
    join_url: Mapped[str] = mapped_column(String(500), default="")
    # proposed | confirmed | declined | cancelled
    status: Mapped[str] = mapped_column(String(20), default="proposed", index=True)
    decided_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class Delivery(Base):
    """One outbound delivery to a customer's webhook or CRM, kept until it lands.

    The payload is stored with the row, so a delivery survives a restart and can
    be retried without rebuilding it from data that may have changed since.
    """

    __tablename__ = "deliveries"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("dlv"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    target: Mapped[str] = mapped_column(String(20))  # webhook | hubspot | zoho | pipedrive
    event: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # pending | delivered | failed (failed = every attempt used up)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")
    # Where it is going, for the workspace to see. Never holds a secret.
    endpoint: Mapped[str] = mapped_column(String(500), default="")
    delivered_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class BackgroundJob(Base):
    """One unit of deferred work, kept until it is done.

    `asyncio.create_task` is fine on a host that keeps its process: the task
    outlives the response. On a host that stops the process when the response is
    sent, the work simply vanishes — and losing a call analysis strands a lead
    that a person is waiting on. So the intent is written down first and a worker
    claims it, exactly as `deliveries` and the email outbox already do.

    `key` makes enqueueing idempotent: the same work requested twice is one row,
    which is what makes it safe to enqueue from a provider webhook that retries.
    """

    __tablename__ = "background_jobs"
    __table_args__ = (UniqueConstraint("kind", "key", name="uq_background_job_kind_key"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("job"))
    tenant_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    kind: Mapped[str] = mapped_column(String(40), index=True)
    # Whatever identifies the subject — a call id, a run id. Unique per kind.
    key: Mapped[str] = mapped_column(String(120))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    # pending | done | failed (failed = every attempt used up)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)


class RateCounter(Base):
    """One counter, shared by every instance, for one caller and one window.

    The in-process limiter counts what one instance saw, so with several
    instances the real limit is whatever it was multiplied by however many are
    warm. That is tolerable for a throttle and not tolerable for a control that
    exists to cap spend or slow down credential stuffing, so those count here
    instead.

    Rows are disposable: the window is part of the key, so an old one is simply
    never read again and is swept up by the session-cleanup job.
    """

    __tablename__ = "rate_counters"
    __table_args__ = (UniqueConstraint("bucket", "window_start", name="uq_rate_counter_window"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("rc"))
    # "<rule>|<caller>", where caller is an IP or a tenant id.
    bucket: Mapped[str] = mapped_column(String(200), index=True)
    window_start: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)



# ───────────────────── Call-drop recovery (email re-engagement) ─────────────────────


class RecoveryWorkflow(Base):
    """One attempt to win back a prospect who hung up on the AI call.

    At most one workflow exists per call, and the unique constraint is what makes
    that true under duplicate provider webhooks rather than a prior read.
    """

    __tablename__ = "recovery_workflows"
    __table_args__ = (UniqueConstraint("call_id", name="uq_recovery_call"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("rcv"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    call_id: Mapped[str] = mapped_column(String(40), index=True)
    # pending_email | awaiting_approval | email_sent | waiting_reply | replied
    # | callback_scheduled | needs_human | no_response | bounced | opted_out
    # | completed | cancelled
    status: Mapped[str] = mapped_column(String(30), default="pending_email", index=True)
    trigger_reason: Mapped[str] = mapped_column(String(40), default="immediate_disconnect")
    disconnect_seconds: Mapped[int] = mapped_column(Integer, default=0)
    sequence_number: Mapped[int] = mapped_column(Integer, default=1)

    initial_email_sent_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    followup_count: Mapped[int] = mapped_column(Integer, default=0)
    # The scheduler claims work by this column; NULL means nothing is due.
    next_followup_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    last_reply_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    reply_intent: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    reply_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    reply_summary: Mapped[str] = mapped_column(Text, default="")

    callback_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    callback_timezone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    callback_call_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    handover_reason: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    last_error: Mapped[str] = mapped_column(String(300), default="")

    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)


class EmailMessage(Base):
    """One email in or out, and for outbound the queue row that sends it.

    Outbound rows are claimed with a lease exactly like `Delivery`, so a crash
    mid-send never loses the message and a retry never emails the prospect twice.
    """

    __tablename__ = "email_messages"
    __table_args__ = (UniqueConstraint("tenant_id", "idempotency_key", name="uq_email_idempotency"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("eml"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[Optional[str]] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), nullable=True, index=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    workflow_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)

    direction: Mapped[str] = mapped_column(String(10), default="outbound")  # outbound | inbound
    # recovery_initial | recovery_followup | recovery_reply | recovery_faq_answer
    # | manual | prospect_reply
    message_type: Mapped[str] = mapped_column(String(30), default="recovery_initial")
    followup_number: Mapped[int] = mapped_column(Integer, default=0)
    authored_by: Mapped[str] = mapped_column(String(10), default="ai")  # ai | user | prospect

    from_email: Mapped[str] = mapped_column(String(320), default="")
    to_email: Mapped[str] = mapped_column(String(320), default="")
    subject: Mapped[str] = mapped_column(String(500), default="")
    body_text: Mapped[str] = mapped_column(Text, default="")

    # Threading. `message_id` is the RFC 5322 Message-ID we generate or receive;
    # `thread_root_id` groups a conversation without depending on the provider.
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)
    message_id: Mapped[Optional[str]] = mapped_column(String(300), nullable=True, index=True)
    in_reply_to: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    thread_root_id: Mapped[Optional[str]] = mapped_column(String(300), nullable=True, index=True)

    # queued | sending | sent | delivered | bounced | complained | failed | received
    delivery_status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    # Set by the caller so a retried job reuses this row instead of sending again.
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")

    # Human review. `not_required` is the default because most recovery mail is
    # sent by the automation; a campaign asking for approval parks its drafts at
    # `pending`, and the outbox only ever picks up not_required or approved.
    # not_required | pending | approved | rejected
    approval_status: Mapped[str] = mapped_column(String(20), default="not_required", index=True)
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    review_note: Mapped[str] = mapped_column(String(300), default="")
    # What stored knowledge an AI-written answer was built from, so a reviewer can
    # check the claim without re-running the model.
    answer_sources: Mapped[list[str]] = mapped_column(JSON, default=list)

    sent_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)


class EmailReplyAnalysis(Base):
    """What the AI made of one inbound reply, kept as structured fields.

    Stored apart from the message so re-classifying never rewrites the prospect's
    actual words, and so every automated decision stays auditable.
    """

    __tablename__ = "email_reply_analyses"
    __table_args__ = (UniqueConstraint("email_message_id", name="uq_reply_analysis_message"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("rpa"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    email_message_id: Mapped[str] = mapped_column(String(40), index=True)
    workflow_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)

    intent: Mapped[str] = mapped_column(String(40), default="UNCLEAR", index=True)
    sentiment: Mapped[str] = mapped_column(String(20), default="neutral")
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    interested: Mapped[bool] = mapped_column(Boolean, default=False)
    callback_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    requested_datetime_text: Mapped[str] = mapped_column(String(200), default="")
    resolved_callback_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    timezone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    requires_human: Mapped[bool] = mapped_column(Boolean, default=False)
    is_auto_reply: Mapped[bool] = mapped_column(Boolean, default=False)
    return_date: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    questions: Mapped[list[str]] = mapped_column(JSON, default=list)
    raw_output: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class EmailSuppression(Base):
    """An address this tenant must not email again.

    `DoNotCall` covers phone numbers; this is its email counterpart, and both are
    checked before any outreach leaves the system.
    """

    __tablename__ = "email_suppressions"
    __table_args__ = (UniqueConstraint("tenant_id", "email", name="uq_suppression_tenant_email"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("sup"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    email: Mapped[str] = mapped_column(String(320), index=True)
    # unsubscribe | negative_reply | hard_bounce | complaint | manual
    reason: Mapped[str] = mapped_column(String(30), default="unsubscribe")
    source_message_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)


class AuthSession(Base):
    """One sign-in on one device. Revoking the row ends access immediately.

    The refresh token is stored only as a SHA-256 hash: a leaked database backup
    cannot be used to sign in. `previous_refresh_hash` keeps the token replaced
    at the last refresh, so a stolen copy being replayed is detectable.
    """

    __tablename__ = "auth_sessions"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("ses"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    refresh_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    previous_refresh_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    last_used_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # signed_out | signed_out_everywhere | password_changed | token_reused | expired
    revoked_reason: Mapped[str] = mapped_column(String(40), default="")
    user_agent: Mapped[str] = mapped_column(String(300), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")


# ───────────────────── Human handoff: booking link by SMS ─────────────────────


class BookingInvite(Base):
    """A booking link texted to a prospect who asked for a person on a call.

    One per source call (the unique constraint, not a prior read, is what makes a
    retried webhook produce one invite). `status` is the booking side only; how
    the text itself fared lives on `SmsMessage`, so a late delivery report can
    never move a booking backwards.
    """

    __tablename__ = "booking_invites"
    __table_args__ = (UniqueConstraint("source_call_id", name="uq_booking_invite_call"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("bki"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    source_call_id: Mapped[str] = mapped_column(String(40), index=True)
    # Unguessable capability for the public booking page (secrets.token_urlsafe).
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    phone: Mapped[str] = mapped_column(String(40))  # E.164, the number the prospect agreed to
    reason: Mapped[str] = mapped_column(String(40), default="prospect_requested_human")
    # waiting | booked | paused | stopped | expired
    status: Mapped[str] = mapped_column(String(20), default="waiting", index=True)
    consent_recorded_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    sent_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    first_opened_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_opened_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    booked_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    calendly_event_uri: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    calendly_invitee_uri: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    meeting_start_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # How the Calendly booking was tied to this invite: token | email | phone
    match_method: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    followup_count: Mapped[int] = mapped_column(Integer, default=0)
    # The follow-up scheduler claims work by this column; NULL means nothing is due.
    next_followup_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    followup_lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_followup_call_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    stopped_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # manual | opted_out | do_not_call | not_interested | expired
    stop_reason: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime())
    error: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class SmsMessage(Base):
    """One text message, and the queue row that sends it.

    Our id doubles as the gateway's message id, so a retried submission is
    refused by the gateway as a duplicate instead of texting the prospect twice.
    """

    __tablename__ = "sms_messages"
    __table_args__ = (UniqueConstraint("tenant_id", "idempotency_key", name="uq_sms_idempotency"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("sms"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    booking_invite_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    lead_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True, index=True)
    # outbound: a text we send. inbound: the prospect's reply, from the phone's
    # signed webhook (recipient then holds the sender's number).
    direction: Mapped[str] = mapped_column(String(10), default="outbound", server_default="outbound")
    purpose: Mapped[str] = mapped_column(String(20), default="booking_link")  # booking_link | resend | test | reply
    provider: Mapped[str] = mapped_column(String(20), default="smsgate")
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    recipient: Mapped[str] = mapped_column(String(40))
    body: Mapped[str] = mapped_column(Text, default="")
    # queued | processed | sent | delivered | failed — only ever moves forward.
    # An inbound reply is `received`.
    status: Mapped[str] = mapped_column(String(20), default="queued", index=True)
    provider_state: Mapped[str] = mapped_column(String(20), default="")
    idempotency_key: Mapped[str] = mapped_column(String(120))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    # When the worker next submits (no provider id yet) or polls the gateway.
    next_check_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    lease_until: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")
    submitted_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class ContactPlan(Base):
    """The follow-up state for one lead after calls that did not reach them.

    One row per lead (the unique constraint makes a retried webhook reuse it). It
    records the latest outcome, owns callbacks the prospect asked for by SMS or that
    a person scheduled, and pauses automatic calling while a reply is awaited.
    Routine retries are still carried by the campaign enrolment or the call, so the
    existing diallers place them; `services/followup.py` gates every dialler.
    """

    __tablename__ = "contact_plans"
    __table_args__ = (UniqueConstraint("tenant_id", "lead_id", name="uq_contact_plan_lead"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("cpl"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    # idle | retry_scheduled | callback_scheduled | dialing | awaiting_reply
    # | awaiting_confirmation | email_only | done | cancelled | stopped
    state: Mapped[str] = mapped_column(String(30), default="idle", index=True)
    last_call_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    last_outcome: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    last_attempt_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # Set only while the plan itself will dial (a requested or rescheduled callback).
    next_attempt_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True, index=True)
    next_source: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # automatic | lead_requested | manual
    retry_reason: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    # An alternative time offered by SMS, waiting for the prospect's YES.
    proposed_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    # "tomorrow morning": the day (YYYY-MM-DD, local) and part of day still missing a time.
    pending_day: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    pending_part: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)
    # The number our follow-up texts went to; replies are matched against it.
    sms_phone: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    last_sms_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_inbound_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    auto_replies: Mapped[int] = mapped_column(Integer, default=0)
    callback_call_id: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    stop_reason: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    note: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


class CrmConnection(Base):
    """A workspace's connection to a CRM other than HubSpot: Zoho CRM or Pipedrive.

    Each CRM authenticates differently, so the credentials are one encrypted JSON
    blob. Zoho also issues an access token that lasts an hour and limits how often
    one may be minted, so the current one is kept here and reused until it expires.
    """

    __tablename__ = "crm_connections"
    __table_args__ = (UniqueConstraint("tenant_id", "provider", name="uq_crm_connection_provider"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=lambda: new_id("crm"))
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(20))  # zoho | pipedrive
    credentials_enc: Mapped[str] = mapped_column(Text)
    # Where requests go: Zoho's api_domain for the account's data centre, or the
    # Pipedrive company's own domain. Never a secret.
    api_base: Mapped[str] = mapped_column(String(200), default="")
    # The organisation or company the credentials belong to, shown in Settings.
    account_label: Mapped[str] = mapped_column(String(200), default="")
    access_token_enc: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    access_expires_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    connected_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(UTCDateTime(), nullable=True)
    last_error: Mapped[str] = mapped_column(String(300), default="")
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, onupdate=utcnow)


# ───────────────────────────── Platform operations ─────────────────────────────

class JobLock(Base):
    """One row per background job, so only one instance runs it at a time.

    Not tenant-scoped: it guards the platform's own schedulers. A holder that
    crashes never blocks the job permanently — the lease simply expires.
    """

    __tablename__ = "job_locks"

    name: Mapped[str] = mapped_column(String(50), primary_key=True)
    holder: Mapped[str] = mapped_column(String(120), default="")
    acquired_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow, index=True)
