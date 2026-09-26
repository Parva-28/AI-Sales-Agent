"""
Campaign engine (journey steps 10-12). Every tick it:
  * starts scheduled campaigns and repeats recurring ones,
  * auto-enrolls fresh discovered leads into Leads + Calling campaigns,
  * dials due enrolments inside each prospect's local calling window,
    respecting Do-Not-Call, concurrency, voice quota and fraud limits,
  * sweeps calls whose webhooks never arrived,
  * completes campaigns whose enrolments are all resolved.
Retries / callbacks / voicemail outcomes are applied from Twilio status webhooks.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify, record_usage
from app.core.entitlements import remaining_voice_seconds, trial_expired
from app.core.fraud import check_call_velocity
from app.db import SessionLocal
from app.models.db_models import (BusinessProfile, Call, Campaign, CampaignLead, DoNotCall, Lead,
                                  RecoveryWorkflow, Tenant, utcnow)
from app.services import call_opening
from app.services.call_analysis import (analyze_call_background, prospect_spoke, schedule_call_retry,
                                        schedule_retry)
from app.services import followup, jobs, recovery
from app.services.enrichment import ENRICHED_PREFIXES
from app.services.phones import phone_digits
from app.services.targeting import location_matches
from app.services.telephony import TelephonyError, place_call, telephony_status
from app.services.timezones import next_monthly_run, valid_tz, within_window

logger = logging.getLogger(__name__)

DUE_STATUSES = ("pending", "no_answer", "busy", "failed", "voicemail", "callback_scheduled")
IN_FLIGHT_CALL_STATUSES = ("queued", "ringing", "in_progress")
BLOCKED_LEAD_STATUSES = ("do_not_call", "not_interested", "interested", "handed_off", "contacted", "callback")
RECURRENCE_DELTA = {"daily": timedelta(days=1), "weekly": timedelta(days=7)}
STALE_CALL_MINUTES = 20
_background: set[asyncio.Task] = set()


def _spawn(coro) -> None:
    task = asyncio.create_task(coro)
    _background.add(task)
    task.add_done_callback(_background.discard)


async def response_blocks_call(db: AsyncSession, lead: Lead, cl: Optional[CampaignLead] = None,
                               requesting_call: Optional[Call] = None) -> bool:
    """A response ends routine outreach, even if AI analysis failed or status was edited.

    Only the record holding the latest explicit callback request may call again: the
    enrolment inside a campaign, or `requesting_call` for a one-off "Call now", which has
    no enrolment to carry it. Browser practice calls are not contact with the real prospect.
    """
    from_enrolment = bool(cl and cl.status == "callback_scheduled" and cl.callback_at)
    from_call = bool(not cl and requesting_call and requesting_call.agent_outcome == "callback"
                     and requesting_call.callback_requested_at)
    requested_callback = from_enrolment or from_call
    if lead.status in BLOCKED_LEAD_STATUSES and not (lead.status == "callback" and requested_callback):
        return True
    calls = (await db.execute(select(Call).where(
        Call.tenant_id == lead.tenant_id, Call.lead_id == lead.id, Call.channel == "phone",
    ).order_by(Call.created_at.desc()))).scalars().all()
    latest_response = next((c for c in calls if prospect_spoke(c)), None)
    if not latest_response:
        return requested_callback  # Never dial an unsubstantiated callback.
    if cl:
        return not (from_enrolment and cl.last_call_id == latest_response.id
                    and latest_response.agent_outcome == "callback"
                    and latest_response.callback_requested_at == cl.callback_at)
    # The call asking for the callback must be the one the prospect actually spoke on,
    # so an older request cannot reopen a conversation that has since moved on.
    return not (from_call and requesting_call.id == latest_response.id)


async def enroll_leads(db: AsyncSession, campaign: Campaign, lead_ids: list[str]) -> dict:
    leads = (await db.execute(select(Lead).where(Lead.tenant_id == campaign.tenant_id, Lead.id.in_(lead_ids)))).scalars().all()
    existing = set((await db.execute(select(CampaignLead.lead_id).where(CampaignLead.campaign_id == campaign.id))).scalars().all())
    added, skipped = 0, []
    for lead in leads:
        if lead.id in existing:
            continue
        if not lead.phone:
            skipped.append({"leadId": lead.id, "reason": "No phone number"})
            continue
        if not location_matches(lead.location, lead.country, campaign.target_regions or []):
            skipped.append({"leadId": lead.id, "reason": "Outside this campaign's target regions"})
            continue
        if await response_blocks_call(db, lead):
            skipped.append({"leadId": lead.id, "reason": "Already responded or opted out; follow up personally"})
            continue
        db.add(CampaignLead(tenant_id=campaign.tenant_id, campaign_id=campaign.id, lead_id=lead.id, status="pending"))
        if lead.status in ("new", "reviewed"):
            lead.status = "in_campaign"
        added += 1
    return {"added": added, "skipped": skipped}


async def campaign_stats(db: AsyncSession, campaign_id: str) -> dict[str, int]:
    rows = (await db.execute(select(CampaignLead.status, func.count(CampaignLead.id))
                             .where(CampaignLead.campaign_id == campaign_id).group_by(CampaignLead.status))).all()
    stats = {status: count for status, count in rows}
    stats["total"] = sum(stats.values())
    calls = (await db.execute(select(func.count(Call.id), func.coalesce(func.sum(Call.duration_seconds), 0))
                              .where(Call.campaign_id == campaign_id))).one()
    stats["calls"], stats["talkSeconds"] = int(calls[0]), int(calls[1])
    stats["hot"] = (await db.execute(select(func.count(Call.id)).where(
        Call.campaign_id == campaign_id, Call.interest_level == "hot"))).scalar_one()
    return stats


async def launch(db: AsyncSession, campaign: Campaign) -> None:
    now = utcnow()
    if not campaign.start_at:
        campaign.start_at = now
    if campaign.start_at and campaign.start_at > now:
        campaign.status = "scheduled"
        campaign.next_run_at = campaign.start_at
    else:
        campaign.status = "running"
        campaign.run_count = max(campaign.run_count, 1)
        campaign.next_run_at = None


async def _start_due_campaigns(db: AsyncSession, now: datetime) -> None:
    due = (await db.execute(select(Campaign).where(Campaign.status == "scheduled", Campaign.next_run_at <= now))).scalars().all()
    for campaign in due:
        if campaign.run_count >= 1:
            # Re-run only unanswered prospects; completed conversations stay with the team.
            rows = (await db.execute(select(CampaignLead).where(
                CampaignLead.tenant_id == campaign.tenant_id,
                CampaignLead.campaign_id == campaign.id,
                CampaignLead.status.in_(("unreachable", "voicemail", "no_answer", "busy", "failed", "pending")),
                or_(CampaignLead.outcome.is_(None), CampaignLead.outcome.notin_(("not_interested", "do_not_call"))),
            ))).scalars().all()
            for cl in rows:
                lead = (await db.execute(select(Lead).where(
                    Lead.tenant_id == campaign.tenant_id, Lead.id == cl.lead_id))).scalar_one_or_none()
                if not lead or await response_blocks_call(db, lead):
                    cl.status, cl.next_attempt_at = "skipped", None
                    cl.skip_reason = "Already responded; follow up personally"
                    continue
                cl.status, cl.attempts, cl.next_attempt_at, cl.outcome = "pending", 0, None, None
        campaign.status = "running"
        campaign.run_count += 1
        campaign.next_run_at = None
        notify(db, campaign.tenant_id, "campaign.started", f"Campaign '{campaign.name}' started",
               f"Run #{campaign.run_count}", f"/campaigns/{campaign.id}")


async def _auto_enroll(db: AsyncSession, campaign: Campaign) -> None:
    enrolled = select(CampaignLead.lead_id).where(CampaignLead.campaign_id == campaign.id)
    # A phone that contact discovery found after the lead was generated is never
    # dialled on its own: finding a contact must not place a call. A person adds
    # those leads to a campaign themselves.
    phone_source = func.coalesce(Lead.field_sources["phone"].as_string(), "")
    candidates = (await db.execute(select(Lead.id).where(
        Lead.tenant_id == campaign.tenant_id,
        Lead.origin == "discovered",
        Lead.phone.is_not(None),
        Lead.fit_total >= campaign.auto_enroll_min_fit,
        Lead.status.in_(("new", "reviewed")),
        Lead.id.notin_(enrolled),
        *(phone_source.notlike(f"{prefix}%") for prefix in ENRICHED_PREFIXES),
    ).limit(50))).scalars().all()
    if candidates:
        await enroll_leads(db, campaign, list(candidates))


async def _sweep_stale_calls(db: AsyncSession, now: datetime) -> None:
    stale = (await db.execute(select(Call).where(
        Call.status.in_(IN_FLIGHT_CALL_STATUSES), Call.channel == "phone",
        Call.created_at < now - timedelta(minutes=STALE_CALL_MINUTES)))).scalars().all()
    for call in stale:
        call.status, call.error = "failed", "No status update received from the telephony provider."
        call.ended_at = now
        call.contact_outcome = followup.TECHNICAL  # we lost track of it; nothing says their phone rang
        if call.campaign_lead_id:
            cl = await db.get(CampaignLead, call.campaign_lead_id)
            campaign = await db.get(Campaign, call.campaign_id) if call.campaign_id else None
            if cl and cl.status == "calling":
                schedule_retry(cl, campaign, "failed")


async def _in_flight(db: AsyncSession, tenant_id: str) -> int:
    return (await db.execute(select(func.count(Call.id)).where(
        Call.tenant_id == tenant_id, Call.status.in_(IN_FLIGHT_CALL_STATUSES), Call.channel == "phone"))).scalar_one()


async def _numbers_on_a_call(db: AsyncSession, tenant_id: str) -> set[str]:
    """Digits of every number this workspace is on a call with right now.

    Several leads can share one phone (a switchboard, or a demo list that all rings
    the one verified test phone). Dialling it again mid-call only gets a busy
    signal, which spends one of that lead's attempts for nothing.
    """
    return {phone_digits(n) for n in (await db.execute(select(Call.to_number).where(
        Call.tenant_id == tenant_id, Call.status.in_(IN_FLIGHT_CALL_STATUSES), Call.channel == "phone",
        Call.to_number.is_not(None)))).scalars()}


async def create_and_dial(db: AsyncSession, tenant: Tenant, lead: Lead, campaign: Optional[Campaign],
                          cl: Optional[CampaignLead], language: str) -> Call:
    call = Call(
        tenant_id=tenant.id, lead_id=lead.id, campaign_id=campaign.id if campaign else None,
        campaign_lead_id=cl.id if cl else None, direction="outbound", channel="phone",
        to_number=lead.phone, status="queued", language=language,
    )
    db.add(call)
    await db.flush()
    if cl:
        cl.status, cl.attempts, cl.last_attempt_at, cl.last_call_id = "calling", cl.attempts + 1, utcnow(), call.id
    try:
        call.provider_call_sid = await place_call(tenant, call, voicemail_detection=campaign.voicemail_enabled if campaign else True)
    except TelephonyError as e:
        call.status, call.error, call.ended_at = "failed", str(e), utcnow()
        await followup.record_dial_failure(db, call, e)
        if cl and call.contact_outcome == followup.INVALID:
            # A number Twilio calls invalid is not tried again.
            cl.status, cl.outcome, cl.next_attempt_at = "skipped", followup.INVALID, None
            cl.skip_reason = "Invalid phone number"
        elif cl:
            schedule_retry(cl, campaign, "failed")
        raise
    audit(db, "call.placed", tenant_id=tenant.id, target_type="call", target_id=call.id,
          detail={"lead_id": lead.id, "campaign_id": call.campaign_id})
    # Write and voice the first line while the phone rings: the answer webhook is on a
    # deadline the agent cannot meet from a standing start.
    #
    # Deliberately still a spawned task, and deliberately skipped where a spawned
    # task cannot finish. The result is held in this process's memory and read by
    # the answer webhook, so it is only ever useful when the same process serves
    # both — the case a long-lived server guarantees and a per-request one cannot.
    # Where it cannot, preparing would spend a model call and a synthesis on a
    # result nobody can read; the agent simply generates the line live instead,
    # which is the existing fallback.
    if settings.prepares_call_openings:
        _spawn(call_opening.prepare(call.id))
    return call


async def _process_campaign(db: AsyncSession, campaign: Campaign, now: datetime) -> None:
    tenant = await db.get(Tenant, campaign.tenant_id)
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant.id))).scalar_one_or_none()

    pause_reason = None
    if tenant.status == "suspended" or trial_expired(tenant) or not tenant.calling_enabled:
        pause_reason = "Your subscription does not currently allow AI calling."
    elif not profile or profile.validation_status != "approved":
        pause_reason = "Your offering must be approved for AI selling before calls can be placed."
    elif not telephony_status(tenant)["ready"]:
        pause_reason = telephony_status(tenant)["reason"]
    elif await remaining_voice_seconds(db, tenant) <= 0:
        pause_reason = "Monthly voice minutes are used up. Upgrade or add minutes to continue."
    if pause_reason:
        campaign.status = "paused"
        notify(db, tenant.id, "campaign.paused", f"Campaign '{campaign.name}' paused", pause_reason, f"/campaigns/{campaign.id}")
        return

    if campaign.mode == "leads_and_calling":
        await _auto_enroll(db, campaign)
        await db.flush()

    dnc = {phone_digits(p) for p in (await db.execute(select(DoNotCall.phone).where(DoNotCall.tenant_id == tenant.id))).scalars()}
    capacity = settings.max_concurrent_calls_per_tenant - await _in_flight(db, tenant.id)
    on_a_call = await _numbers_on_a_call(db, tenant.id)

    due = (await db.execute(
        select(CampaignLead, Lead).join(Lead, Lead.id == CampaignLead.lead_id).where(
            CampaignLead.campaign_id == campaign.id,
            CampaignLead.status.in_(DUE_STATUSES),
            or_(CampaignLead.next_attempt_at.is_(None), CampaignLead.next_attempt_at <= now),
        ).order_by(CampaignLead.callback_at.is_(None), Lead.fit_total.desc()).limit(50)
    )).all()

    for cl, lead in due:
        if capacity <= 0:
            break
        if await response_blocks_call(db, lead, cl) or phone_digits(lead.phone) in dnc or not lead.phone:
            cl.status, cl.skip_reason, cl.next_attempt_at = "skipped", "Already responded or opted out; follow up personally" if lead.phone else "No phone", None
            continue
        if cl.status != "callback_scheduled" and cl.attempts >= campaign.max_attempts:
            cl.status, cl.next_attempt_at = "unreachable", None
            continue
        tz = (valid_tz(lead.timezone) if campaign.respect_lead_timezone else None) or campaign.default_timezone
        # Callbacks the prospect asked for are honoured at the agreed time, even outside the window.
        requested = cl.status == "callback_scheduled"
        if not requested and not within_window(now, tz, campaign.window_start, campaign.window_end):
            continue
        # Calling hours, the daily attempt limit, one call per lead at a time, and a
        # prospect who is being asked for a time by SMS (services/followup.py).
        gate = await followup.dial_gate(db, lead, now, campaign=campaign, requested=requested)
        if gate:
            if gate.retry_at:
                cl.next_attempt_at = gate.retry_at
            elif gate.reason.startswith("plan_"):
                cl.status, cl.next_attempt_at = "followup", None  # the lead's plan carries it now
            continue
        if phone_digits(lead.phone) in on_a_call:
            continue  # stays due; dialled on a later tick, once that call has ended
        if not await check_call_velocity(db, tenant.id):
            campaign.status = "paused"
            notify(db, tenant.id, "campaign.paused", f"Campaign '{campaign.name}' paused",
                   "Unusually high call volume was detected. Contact support to resume.", f"/campaigns/{campaign.id}")
            return
        try:
            placed = await create_and_dial(db, tenant, lead, campaign, cl, lead.preferred_language or campaign.language)
            if requested:
                placed.dial_purpose = "callback"
            capacity -= 1
            on_a_call.add(phone_digits(lead.phone))
        except TelephonyError as e:
            logger.warning("Dial failed for campaign %s: %s", campaign.id, e)
            campaign.status = "paused"
            notify(db, tenant.id, "campaign.paused", f"Campaign '{campaign.name}' paused", str(e), f"/campaigns/{campaign.id}")
            return

    await _maybe_finish(db, campaign, now)


async def _maybe_finish(db: AsyncSession, campaign: Campaign, now: datetime) -> None:
    open_count = (await db.execute(select(func.count(CampaignLead.id)).where(
        CampaignLead.campaign_id == campaign.id,
        or_(CampaignLead.status.in_(DUE_STATUSES), CampaignLead.status == "calling")))).scalar_one()
    if open_count or campaign.mode == "leads_and_calling" and campaign.recurrence == "none":
        return
    stats = await campaign_stats(db, campaign.id)
    if campaign.recurrence in (*RECURRENCE_DELTA, "monthly"):
        campaign.status = "scheduled"
        campaign.next_run_at = (next_monthly_run(now, campaign.start_at or campaign.created_at, campaign.default_timezone)
                                if campaign.recurrence == "monthly" else now + RECURRENCE_DELTA[campaign.recurrence])
        body = f"Run #{campaign.run_count} finished. Next run: {campaign.next_run_at.date().isoformat()}."
    else:
        campaign.status = "completed"
        body = "All prospects have been reached or exhausted their attempts."
    notify(db, campaign.tenant_id, "campaign.completed", f"Campaign '{campaign.name}' finished a run",
           f"{body} {stats.get('handed_off', 0)} interested, {stats.get('callback_scheduled', 0)} callbacks, "
           f"{stats.get('unreachable', 0)} unreachable.", f"/campaigns/{campaign.id}")


async def _place_due_retries(db: AsyncSession, now: datetime) -> None:
    """Dial the retries owed to calls placed outside a campaign.

    Every guard the campaign path applies is applied here too — a retry is still an
    outbound call to a real person, and must respect Do-Not-Call, a prospect who has
    since responded, the voice-minute quota and the velocity limit.
    """
    due = (await db.execute(select(Call).where(
        Call.next_retry_at.is_not(None), Call.next_retry_at <= now,
        Call.retry_cancelled.is_(False), Call.campaign_lead_id.is_(None),
    ).order_by(Call.next_retry_at).limit(20))).scalars().all()

    for previous in due:
        # Clear the marker first: a retry that fails its checks must not be retried
        # on every tick from now on.
        previous.next_retry_at = None
        lead = await db.get(Lead, previous.lead_id) if previous.lead_id else None
        tenant = await db.get(Tenant, previous.tenant_id)
        if not lead or not tenant or not lead.phone or tenant.status != "active":
            continue
        if await response_blocks_call(db, lead, requesting_call=previous):
            continue
        dnc = {phone_digits(x) for x in (await db.execute(
            select(DoNotCall.phone).where(DoNotCall.tenant_id == tenant.id))).scalars()}
        if phone_digits(lead.phone) in dnc or lead.status == "do_not_call":
            continue
        if not telephony_status(tenant)["ready"] or await remaining_voice_seconds(db, tenant) <= 0:
            continue
        if (settings.max_concurrent_calls_per_tenant - await _in_flight(db, tenant.id) <= 0
                or phone_digits(lead.phone) in await _numbers_on_a_call(db, tenant.id)):
            previous.next_retry_at = now + timedelta(minutes=5)  # busy right now; look again shortly
            continue
        requested = previous.agent_outcome == "callback" and previous.callback_requested_at is not None
        gate = await followup.dial_gate(db, lead, now, requested=requested)
        if gate:
            # Outside calling hours or over today's limit: look again when allowed. A
            # lead whose plan is waiting on their reply is not rung meanwhile.
            previous.next_retry_at = gate.retry_at
            continue
        if not await check_call_velocity(db, tenant.id):
            continue
        try:
            retry = await create_and_dial(db, tenant, lead, None, None, previous.language)
            retry.attempt_number = previous.attempt_number + 1
            if requested:
                retry.dial_purpose = "callback"
        except TelephonyError as e:
            logger.warning("Retry dial failed for call %s: %s", previous.id, e)
            notify(db, tenant.id, "call.retry_failed", "Could not retry a call",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'}: {e}", f"/calls/{previous.id}")



async def _place_due_recovery_callbacks(db: AsyncSession, now: datetime) -> None:
    """Dial the callbacks prospects asked for by email.

    These are the strongest leads the platform has — someone who hung up on a
    cold AI call and then wrote back naming a time. Every guard the ordinary
    dialler applies still applies: the prospect can have opted out, or the
    workspace can have run out of voice minutes, between the reply and the hour
    they chose.

    `response_blocks_call` is deliberately not consulted. It exists to stop
    routine outreach to someone who already responded, and that is exactly who
    this is — the reply itself is the permission.
    """
    due = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.status == "callback_scheduled",
        RecoveryWorkflow.callback_at.is_not(None),
        RecoveryWorkflow.callback_at <= now,
        RecoveryWorkflow.callback_call_id.is_(None),
        RecoveryWorkflow.paused.is_(False),
    ).order_by(RecoveryWorkflow.callback_at).limit(20))).scalars().all()

    for workflow in due:
        lead = await db.get(Lead, workflow.lead_id)
        tenant = await db.get(Tenant, workflow.tenant_id)
        campaign = await db.get(Campaign, workflow.campaign_id) if workflow.campaign_id else None
        if not lead or not tenant or not lead.phone or tenant.status != "active":
            workflow.callback_at = None
            workflow.last_error = "callback_not_possible"
            continue
        if lead.status == "do_not_call":
            workflow.status, workflow.callback_at = "opted_out", None
            workflow.completed_at = now
            continue
        dnc = {phone_digits(x) for x in (await db.execute(
            select(DoNotCall.phone).where(DoNotCall.tenant_id == tenant.id))).scalars()}
        if phone_digits(lead.phone) in dnc:
            workflow.status, workflow.callback_at = "opted_out", None
            workflow.completed_at = now
            continue
        if not telephony_status(tenant)["ready"] or await remaining_voice_seconds(db, tenant) <= 0:
            workflow.callback_at = now + timedelta(minutes=30)  # look again shortly
            continue
        if (settings.max_concurrent_calls_per_tenant - await _in_flight(db, tenant.id) <= 0
                or phone_digits(lead.phone) in await _numbers_on_a_call(db, tenant.id)):
            workflow.callback_at = now + timedelta(minutes=5)
            continue
        if not await check_call_velocity(db, tenant.id):
            workflow.callback_at = now + timedelta(minutes=30)
            continue
        if await followup.call_in_progress(db, lead):
            workflow.callback_at = now + timedelta(minutes=2)  # never two calls to one person at once
            continue
        try:
            call = await create_and_dial(db, tenant, lead, campaign, None,
                                         lead.preferred_language or (campaign.language if campaign else "en"))
            call.dial_purpose = "callback"
        except TelephonyError as e:
            logger.warning("Recovery callback dial failed for workflow %s: %s", workflow.id, e)
            workflow.last_error = str(e)[:300]
            workflow.callback_at = now + timedelta(minutes=30)
            notify(db, tenant.id, "recovery.callback_failed", "Could not place a promised callback",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'}: {e}", f"/leads/{lead.id}")
            continue
        workflow.callback_call_id = call.id
        # Stays callback_scheduled until the call itself resolves the workflow.
        audit(db, "recovery.callback_placed", tenant_id=tenant.id, target_type="lead", target_id=lead.id,
              detail={"workflowId": workflow.id, "callId": call.id})


async def tick() -> None:
    now = utcnow()
    async with SessionLocal() as db:
        try:
            await _sweep_stale_calls(db, now)
            if settings.automatic_calls_paused:
                # Nothing is dialled automatically; what goes overdue meanwhile is
                # expired rather than saved up to fire all at once on resume.
                await followup.expire_stale(db, now)
                await db.commit()
                return
            await _place_due_retries(db, now)
            await _place_due_recovery_callbacks(db, now)
            await followup.place_due(db, now)
            await _start_due_campaigns(db, now)
            await db.commit()
            running = (await db.execute(select(Campaign).where(Campaign.status == "running"))).scalars().all()
            for campaign in running:
                try:
                    await _process_campaign(db, campaign, now)
                    await db.commit()
                except Exception:
                    logger.exception("Campaign %s tick failed", campaign.id)
                    await db.rollback()
        except Exception:
            logger.exception("Campaign engine tick failed")
            await db.rollback()


# ───────────────────────────── Webhook outcome handling ─────────────────────────────

TWILIO_TERMINAL = {"completed", "busy", "no-answer", "failed", "canceled"}


async def handle_status(db: AsyncSession, call: Call, twilio_status: str, duration: int, answered_by: Optional[str],
                        sip_code: str = "") -> None:
    if answered_by:
        call.answered_by = answered_by
    if twilio_status == "ringing" and call.status == "queued":
        call.status = "ringing"
        return
    if twilio_status == "in-progress" and call.status in ("queued", "ringing"):
        call.status, call.started_at = "in_progress", call.started_at or utcnow()
        return
    if twilio_status not in TWILIO_TERMINAL or call.ended_at:
        return

    call.ended_at = utcnow()
    call.duration_seconds = duration or call.duration_seconds
    if call.duration_seconds:
        record_usage(db, call.tenant_id, "voice_seconds", call.duration_seconds, call.id)

    if call.status != "voicemail":
        call.status = {"completed": "completed", "busy": "busy", "no-answer": "no_answer",
                       "failed": "failed", "canceled": "canceled"}[twilio_status]

    cl = await db.get(CampaignLead, call.campaign_lead_id) if call.campaign_lead_id else None
    campaign = await db.get(Campaign, call.campaign_id) if call.campaign_id else None

    # Classify the call before anything acts on it, and start email recovery when
    # the prospect answered and hung up on the agent within seconds. Until this
    # ran, such a call was indistinguishable from nobody picking up and it burned
    # a retry attempt. `recovered` is only true once an email sequence really
    # started — a drop we cannot email still follows the ordinary retry path,
    # because going quiet would be worse than calling back.
    try:
        _, recovered = await recovery.handle_call_outcome(db, call, campaign)
    except Exception:  # a recovery failure must never lose the call's own result
        logger.exception("Recovery handling failed for call %s", call.id)
        recovered = False

    # What the attempt achieved with the person, apart from what the provider said:
    # "completed" with only a "hello?" is not a conversation (services/followup.py).
    contact = followup.classify(call, sip_code)
    call.contact_outcome = contact
    outbound_phone = call.direction == "outbound" and call.channel == "phone"
    # Someone who picked up and hung up before any conversation is asked for a good
    # time by SMS or email, rather than rung straight back.
    ask_instead = bool(outbound_phone and contact == followup.ENDED_EARLY and not recovered
                       and await followup.can_ask_for_time(db, call))

    if (call.status == "completed" and any(t.get("speaker") == "prospect" for t in call.transcript or [])
            and contact != followup.ENDED_EARLY):
        # Queued rather than spawned: analysis resolves the enrolment, so losing
        # it to a process that ended would strand the lead. The row is claimed
        # by the jobs worker and survives a restart either way.
        await jobs.enqueue(db, "call_analysis", key=call.id,
                           payload={"callId": call.id}, tenant_id=call.tenant_id)
    elif cl and cl.status == "calling":
        if recovered:
            # Redialling immediately is exactly what made them hang up, so the
            # enrolment stands down and the email sequence carries the lead.
            cl.status, cl.outcome = "completed", recovery.OUTCOME_IMMEDIATE_DISCONNECT
        elif ask_instead:
            # The lead's plan waits for their answer; the enrolment is parked with it.
            cl.status, cl.outcome, cl.next_attempt_at = "followup", followup.ENDED_EARLY, None
        elif contact == followup.INVALID:
            cl.status, cl.outcome, cl.next_attempt_at = "skipped", followup.INVALID, None
            cl.skip_reason = "Invalid phone number"
        else:
            schedule_retry(cl, campaign, followup.retry_outcome(call, contact))
        call.analyzed = True
        call.summary = _summary(call, contact, recovered, ask_instead)
    elif not cl and outbound_phone:
        # A "Call now" that nobody picked up. Campaign calls are retried through
        # their enrolment; this one has only itself to count attempts on. A drop
        # now being recovered by email is not redialled — that email is the next
        # contact, and two channels at once is what makes outreach feel like spam.
        # A booking follow-up is already the one extra call the prospect gets;
        # retrying it would turn one follow-up into several.
        if not recovered and not call.booking_invite_id and not ask_instead and contact != followup.INVALID:
            schedule_call_retry(call, await db.get(Lead, call.lead_id) if call.lead_id else None,
                                followup.retry_outcome(call, contact))
        call.analyzed = True
        call.summary = _summary(call, contact, recovered, ask_instead)

    if outbound_phone:
        # One record per lead, one email and one SMS per attempt. A failure here must
        # not lose the call's own result, so it runs inside its own savepoint.
        try:
            async with db.begin_nested():
                await followup.after_attempt(db, call, cl, campaign, recovered=recovered)
        except Exception:
            logger.exception("Follow-up handling failed for call %s", call.id)


def _summary(call: Call, contact: str, recovered: bool, asked: bool) -> str:
    if recovered:
        return (f"Answered, then hung up after {recovery.connected_seconds(call)}s without speaking. "
                "Recovery email sequence started.")
    if contact == followup.ENDED_EARLY:
        return ("Answered, but the call ended before any conversation. "
                + ("Asked for a suitable time by SMS/email instead of calling straight back." if asked
                   else "It will be retried."))
    if contact == followup.INVALID:
        return "The number appears to be invalid, so it will not be called again."
    if contact == followup.UNREACHABLE:
        return "The call could not be connected; the network did not say why."
    return {"voicemail": "Reached voicemail — left a message.",
            "busy": "Line was busy.", "no_answer": "No answer.",
            "failed": "Call could not be connected.",
            "canceled": "Call was canceled."}.get(call.status, "Call ended without a conversation.")
