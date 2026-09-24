"""
Call-drop recovery: when a prospect answers the AI call and hangs up within
seconds, switch channel and email them instead of writing the lead off.

A four-second hangup is not a no-answer. It usually means the person did not
trust an unexpected automated call — which is a problem context can fix, so the
platform sends one plain email explaining who called and why, reads the reply,
and books the callback the prospect asks for.

This module owns the decision (was this a drop worth recovering?) and the state
machine. Composing and sending the mail lives in `recovery_email`, reading the
answer in `reply_classifier`, and the timers in `recovery_runner`.

Everything here is deliberately conservative. The workflow starts only when the
call really connected and nothing was said, never for an opt-out, a bounce or a
prospect who already answered, and at most once per call — the unique constraint
on `recovery_workflows.call_id` is what enforces that under duplicate webhooks,
not a prior read.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify
from app.models.db_models import (Call, Campaign, DoNotCall, EmailSuppression, Lead, RecoveryWorkflow,
                                  Tenant, utcnow)
from app.services.call_analysis import prospect_spoke
from app.services.phones import phone_digits

logger = logging.getLogger(__name__)

# Normalised call outcomes. `Call.status` keeps whatever the provider said;
# this is the vocabulary the product reasons about.
OUTCOME_NO_ANSWER = "no_answer"
OUTCOME_BUSY = "busy"
OUTCOME_VOICEMAIL = "voicemail"
OUTCOME_IMMEDIATE_DISCONNECT = "immediate_disconnect"
OUTCOME_CONVERSATION = "conversation"
OUTCOME_TECHNICAL_FAILURE = "technical_failure"
OUTCOME_CANCELED = "canceled"

# Terminal states: the workflow is over and the scheduler must ignore it.
TERMINAL_STATUSES = ("completed", "cancelled", "opted_out", "no_response", "bounced", "needs_human")

# Why a lead went back to a person. Mirrors Lead.attention_reason.
HANDOVER_NEGATIVE = "negative_response"
HANDOVER_NO_RESPONSE = "no_response_after_recovery"
HANDOVER_BOUNCED = "email_bounced"
HANDOVER_LOW_CONFIDENCE = "ai_low_confidence"
HANDOVER_REQUESTED_HUMAN = "prospect_requested_human"
HANDOVER_COMPLEX_QUESTION = "complex_question"
HANDOVER_MANUAL = "manual_review"


@dataclass(frozen=True)
class RecoverySettings:
    """Campaign settings resolved against the platform defaults.

    A campaign column left NULL means "follow the platform default", so raising
    a default moves every campaign that never expressed its own preference.
    """

    enabled: bool
    disconnect_seconds: int
    initial_delay_minutes: int
    followup_hours: int
    max_followups: int
    auto_reply: bool
    auto_callback: bool
    business_hours_only: bool
    require_approval: bool
    mention_source: bool


def resolve_settings(campaign: Optional[Campaign]) -> RecoverySettings:
    def pick(attr: str, default):
        value = getattr(campaign, attr, None) if campaign else None
        return default if value is None else value

    return RecoverySettings(
        enabled=pick("recovery_enabled", settings.recovery_enabled),
        disconnect_seconds=max(1, int(pick("recovery_disconnect_seconds", settings.recovery_disconnect_seconds))),
        initial_delay_minutes=max(0, int(pick("recovery_initial_delay_minutes", settings.recovery_initial_delay_minutes))),
        followup_hours=max(1, int(pick("recovery_followup_hours", settings.recovery_followup_hours))),
        max_followups=max(0, int(pick("recovery_max_followups", settings.recovery_max_followups))),
        auto_reply=bool(pick("recovery_auto_reply", True)),
        auto_callback=bool(pick("recovery_auto_callback", True)),
        business_hours_only=bool(pick("recovery_business_hours_only", True)),
        require_approval=bool(pick("recovery_require_approval", False)),
        mention_source=bool(pick("recovery_mention_source", True)),
    )


def connected_seconds(call: Call) -> int:
    """How long the prospect was actually on the line.

    Providers report total call duration including ringing. When we know when
    the call was answered, measure from there; otherwise fall back to the
    provider's figure, which only ever over-estimates and so is the safe side —
    it makes a drop look longer and keeps recovery from firing.
    """
    if call.started_at and call.ended_at:
        return max(0, int((call.ended_at - call.started_at).total_seconds()))
    return max(0, int(call.duration_seconds or 0))


def classify_outcome(call: Call, threshold_seconds: int) -> str:
    """Normalise one finished call into a single product-level outcome.

    An immediate disconnect is specifically: the call connected, the prospect
    never said anything, and they were gone within the threshold. A call that
    never connected is a no-answer no matter how short it was.
    """
    if call.status in ("busy",):
        return OUTCOME_BUSY
    if call.status in ("no_answer",):
        return OUTCOME_NO_ANSWER
    if call.status == "voicemail" or call.voicemail_left:
        return OUTCOME_VOICEMAIL
    if call.status == "canceled":
        return OUTCOME_CANCELED
    if call.status == "failed":
        return OUTCOME_TECHNICAL_FAILURE
    if prospect_spoke(call):
        return OUTCOME_CONVERSATION
    # Reached here on a "completed" call with nothing from the prospect. Only a
    # call that genuinely connected can be a drop; `started_at` is set from the
    # provider's in-progress event, so its absence means it never did.
    if not call.started_at:
        return OUTCOME_NO_ANSWER
    if connected_seconds(call) <= threshold_seconds:
        return OUTCOME_IMMEDIATE_DISCONNECT
    # Connected, stayed on a while, still said nothing — dead air, not a drop.
    return OUTCOME_NO_ANSWER


def usable_email(value: Optional[str]) -> str:
    email = (value or "").strip().lower()
    if not email or "@" not in email:
        return ""
    local, _, domain = email.partition("@")
    if not local or "." not in domain or domain.endswith("."):
        return ""
    return email


async def is_suppressed(db: AsyncSession, tenant_id: str, email: str) -> bool:
    if not email:
        return True
    row = (await db.execute(select(EmailSuppression).where(
        EmailSuppression.tenant_id == tenant_id, EmailSuppression.email == email.lower()))).scalar_one_or_none()
    return row is not None


async def suppress(db: AsyncSession, tenant_id: str, email: str, reason: str,
                   source_message_id: Optional[str] = None) -> None:
    """Add an address to this tenant's do-not-email list. Safe to call twice."""
    email = (email or "").strip().lower()
    if not email:
        return
    if await is_suppressed(db, tenant_id, email):
        return
    db.add(EmailSuppression(tenant_id=tenant_id, email=email, reason=reason, source_message_id=source_message_id))
    audit(db, "recovery.email_suppressed", tenant_id=tenant_id, target_type="email",
          target_id=email, detail={"reason": reason})


@dataclass(frozen=True)
class Eligibility:
    ok: bool
    reason: str


async def check_eligibility(db: AsyncSession, call: Call, lead: Optional[Lead],
                            campaign: Optional[Campaign], config: RecoverySettings) -> Eligibility:
    """Every reason a drop must *not* start an email sequence.

    Ordered cheapest-first, and each reason is recorded verbatim on the call so
    the workspace can explain why no email went out.
    """
    if not config.enabled:
        return Eligibility(False, "recovery_disabled")
    if call.channel != "phone" or call.direction != "outbound":
        return Eligibility(False, "not_an_outbound_phone_call")
    if not lead:
        return Eligibility(False, "no_lead")
    if not settings.email_configured:
        return Eligibility(False, "email_provider_not_configured")

    email = usable_email(lead.email)
    if not email:
        return Eligibility(False, "no_email_address")
    if await is_suppressed(db, call.tenant_id, email):
        return Eligibility(False, "email_suppressed")

    # An explicit refusal on any channel ends outreach, whatever this call did.
    if lead.status in ("do_not_call", "not_interested", "interested", "handed_off"):
        return Eligibility(False, f"lead_status_{lead.status}")

    digits = phone_digits(lead.phone or call.to_number or "")
    if digits:
        dnc = (await db.execute(select(DoNotCall).where(
            DoNotCall.tenant_id == call.tenant_id, DoNotCall.phone == digits))).scalar_one_or_none()
        if dnc:
            return Eligibility(False, "do_not_call")

    tenant = await db.get(Tenant, call.tenant_id)
    if not tenant or tenant.status != "active":
        return Eligibility(False, "tenant_inactive")

    if campaign and campaign.status in ("paused", "completed"):
        return Eligibility(False, f"campaign_{campaign.status}")

    # One recovery sequence per lead at a time, and never a second one for the
    # same call. Without this a retried webhook would start a parallel sequence.
    existing = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == call.tenant_id,
        RecoveryWorkflow.lead_id == lead.id,
        RecoveryWorkflow.status.not_in(TERMINAL_STATUSES)))).scalars().first()
    if existing:
        return Eligibility(False, "recovery_already_running")

    # A prospect who already went through a full sequence does not get another
    # one automatically; a person can restart it by hand.
    previous = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == call.tenant_id, RecoveryWorkflow.lead_id == lead.id))).scalars().all()
    if len(previous) >= 1:
        return Eligibility(False, "recovery_already_attempted")

    return Eligibility(True, "")


async def start_workflow(db: AsyncSession, call: Call, lead: Lead, campaign: Optional[Campaign],
                         config: RecoverySettings) -> Optional[RecoveryWorkflow]:
    """Create the workflow and queue the first email. The caller commits.

    Returns None when another instance won the race — the unique constraint on
    call_id is the arbiter, so a duplicate provider webhook is harmless.
    """
    now = utcnow()
    workflow = RecoveryWorkflow(
        tenant_id=call.tenant_id,
        lead_id=lead.id,
        campaign_id=call.campaign_id,
        call_id=call.id,
        status="pending_email",
        trigger_reason=OUTCOME_IMMEDIATE_DISCONNECT,
        disconnect_seconds=connected_seconds(call),
        sequence_number=1,
        next_followup_at=now + timedelta(minutes=config.initial_delay_minutes),
    )
    db.add(workflow)
    try:
        await db.flush()
    except IntegrityError:
        # Another worker already created it for this call.
        await db.rollback()
        logger.info("Recovery workflow already exists for call %s", call.id)
        return None

    audit(db, "recovery.started", tenant_id=call.tenant_id, target_type="lead", target_id=lead.id,
          detail={"callId": call.id, "workflowId": workflow.id,
                  "disconnectSeconds": workflow.disconnect_seconds,
                  "campaignId": call.campaign_id})
    logger.info("Recovery started for lead %s after a %ss disconnect on call %s",
                lead.id, workflow.disconnect_seconds, call.id)
    return workflow


async def handle_call_outcome(db: AsyncSession, call: Call,
                              campaign: Optional[Campaign]) -> tuple[str, bool]:
    """Classify a finished call and start recovery when the drop qualifies.

    Called from the telephony status webhook once the call is terminal. Returns
    the normalised outcome and whether an email sequence actually started — the
    caller needs both, because a drop that could *not* be recovered (no address,
    feature off) must fall back to the ordinary retry rather than go silent.
    """
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    config = resolve_settings(campaign)
    outcome = classify_outcome(call, config.disconnect_seconds)
    call.outcome_class = outcome

    if outcome != OUTCOME_IMMEDIATE_DISCONNECT:
        return outcome, False

    verdict = await check_eligibility(db, call, lead, campaign, config)
    if not verdict.ok:
        audit(db, "recovery.skipped", tenant_id=call.tenant_id, target_type="call", target_id=call.id,
              detail={"reason": verdict.reason, "leadId": call.lead_id})
        logger.info("Immediate disconnect on call %s but recovery skipped: %s", call.id, verdict.reason)
        return outcome, False

    assert lead is not None  # check_eligibility rejects a missing lead
    workflow = await start_workflow(db, call, lead, campaign, config)
    if workflow:
        notify(db, call.tenant_id, "recovery_started",
               f"{lead.prospect_name or lead.company_name or 'A prospect'} hung up — sending a follow-up email",
               f"The call ended after {workflow.disconnect_seconds}s with nothing said. "
               "An email explaining who called is on its way.",
               link=f"/leads/{lead.id}")
    return outcome, workflow is not None


def mark_handover(db: AsyncSession, workflow: RecoveryWorkflow, lead: Optional[Lead], reason: str,
                  status: str = "needs_human") -> None:
    """End the automation and put the lead in front of a person."""
    workflow.status = status
    workflow.handover_reason = reason
    workflow.next_followup_at = None
    workflow.completed_at = utcnow()
    if lead and lead.status not in ("do_not_call", "interested", "not_interested"):
        lead.status = "handed_off"
        lead.attention_reason = reason
    audit(db, "recovery.handover", tenant_id=workflow.tenant_id, target_type="lead",
          target_id=workflow.lead_id, detail={"workflowId": workflow.id, "reason": reason, "status": status})
