"""
Post-call intelligence (journey steps 11-12): transcript -> summary, sentiment,
BANT qualification, interest score, next-best action and a follow-up email;
then update the lead / campaign enrolment and highlight hot prospects.
"""

import logging
from datetime import timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, notify, record_usage
from app.config import settings
from app.db import SessionLocal
from app.core.serializers import call_out, lead_out
from app.models.db_models import Call, Campaign, CampaignLead, DoNotCall, Lead, Tenant, utcnow
from app.services import crm
from app.services.delivery import queue
from app.services.gemini_service import ensure_str_list, gemini_service
from app.services.scoring import clamp
from app.services.timezones import next_time_within_window
from app.services.voice_agent import build_context

logger = logging.getLogger(__name__)
LEVELS = {"hot", "warm", "cold", "not_interested"}


def prospect_spoke(call: Call) -> bool:
    return any(t.get("speaker") == "prospect" and (t.get("text") or "").strip() for t in call.transcript or [])


async def apply_agent_intent(db: AsyncSession, call: Call, intent: str, callback_at=None, meeting_at=None) -> None:
    """Immediate side effects of an intent detected during the live call."""
    call.agent_outcome = intent
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    if intent == "callback" and callback_at:
        call.callback_requested_at = callback_at
    if intent in ("interested", "handoff") and meeting_at:
        # A time spoken on the call is what the prospect asked for, not a booking:
        # nothing has checked it against anyone's calendar.
        call.meeting_at = meeting_at
        who = (lead.prospect_name or lead.company_name or "a prospect") if lead else "a prospect"
        notify(db, call.tenant_id, "meeting.booked", f"Meeting time requested by {who}",
               f"They asked for {meeting_at.strftime('%d %b %Y, %H:%M')} UTC on the AI call. "
               "It is not on a calendar yet — confirm it with them.", "/call-outcomes")
    if intent == "do_not_call" and lead:
        lead.status = "do_not_call"
        if lead.phone and not (await db.execute(select(DoNotCall.id).where(
                DoNotCall.tenant_id == call.tenant_id, DoNotCall.phone == lead.phone))).first():
            db.add(DoNotCall(tenant_id=call.tenant_id, phone=lead.phone, reason="Prospect asked not to be called"))
    if intent in ("not_interested", "do_not_call") and lead:
        from app.services import booking  # the booking service imports the dialler, which imports this module

        # A no on any call ends the booking-link follow-up too.
        await booking.stop_open_invites_for_lead(db, call.tenant_id, lead.id, intent)


async def analyze_call(db: AsyncSession, call: Call) -> Call:
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    if not prospect_spoke(call):
        call.analyzed = True
        call.summary = call.summary or "The prospect did not engage in conversation on this call."
        call.interest_level = call.interest_level or "cold"
        await _update_enrolment(db, call, lead, conversation=False)
        return call

    ctx = await build_context(db, call)
    speakers = {"agent": ctx.agent_name, "system": "[Note]"}  # a system note is not the prospect speaking
    transcript = "\n".join(
        f"{speakers.get(t.get('speaker'), 'Prospect')}: {t.get('text', '')}" for t in call.transcript
    )
    prompt = gemini_service.load_prompt("call_analysis_prompt.txt").format(
        agent_name=ctx.agent_name, company_name=ctx.company_name, signoff=ctx.signoff, services=ctx.services,
        prospect=ctx.prospect_name or "Prospect", prospect_company=ctx.prospect_company, requirement=ctx.requirement,
        agent_outcome=call.agent_outcome or "none", transcript=transcript[:12000],
    )
    try:
        raw = await gemini_service.generate_object(prompt)
    except Exception:
        logger.exception("Call analysis failed for %s", call.id)
        call.error = "AI analysis failed — retry from the call page."
        return call

    level = (raw.get("interest_level") or "cold").lower()
    level = level if level in LEVELS else "cold"
    # The agent's live signal is authoritative for hard outcomes.
    if call.agent_outcome in ("not_interested", "do_not_call"):
        level = "not_interested"
    elif call.agent_outcome in ("interested", "handoff") and level in ("cold", "not_interested"):
        level = "warm"
    qual = raw.get("qualification") if isinstance(raw.get("qualification"), dict) else {}

    call.summary = (raw.get("summary") or "").strip()
    call.sentiment = (raw.get("sentiment") or "neutral").lower()
    call.interest_level = level
    call.interest_score = clamp(raw.get("interest_score"))
    call.qualification = {k: str(qual.get(k) or "Not discussed") for k in ("need", "timeline", "budget", "authority", "current_solution")}
    call.objections = ensure_str_list(raw.get("objections"))[:10]
    call.questions_asked = ensure_str_list(raw.get("questions_asked"))[:10]
    call.next_best_action = (raw.get("next_best_action") or "").strip()
    call.next_best_action_reason = (raw.get("next_best_action_reason") or "").strip()
    call.follow_up_email = (raw.get("follow_up_email") or "").strip()
    call.analyzed = True
    call.error = None
    record_usage(db, call.tenant_id, "ai_request", 1, call.id)
    await _update_enrolment(db, call, lead, conversation=True)
    tenant = await db.get(Tenant, call.tenant_id)
    if tenant:
        queue(db, tenant, "call.analyzed", {"call": call_out(call), "lead": lead_out(lead) if lead else None})
    return call


async def _update_enrolment(db: AsyncSession, call: Call, lead: Optional[Lead], conversation: bool) -> None:
    cl = await db.get(CampaignLead, call.campaign_lead_id) if call.campaign_lead_id else None
    campaign = await db.get(Campaign, call.campaign_id) if call.campaign_id else None

    if not conversation:
        # Answered but silent — treat like no answer so the engine retries.
        if cl and cl.status == "calling":
            schedule_retry(cl, campaign, "no_answer")
        return

    level = call.interest_level
    already_interested = bool(lead and lead.status in ("interested", "handed_off"))
    if lead:
        lead.interest_score = max(lead.interest_score or 0, call.interest_score)
        if already_interested and call.agent_outcome not in ("not_interested", "do_not_call") and level != "not_interested":
            pass  # never downgrade a prospect who already said yes; only an explicit opt-out does
        elif level == "hot" or call.agent_outcome in ("interested", "handoff"):
            lead.status = "interested"
            lead.is_hot = level == "hot" or call.interest_score >= 70
        elif call.agent_outcome == "do_not_call":
            lead.status = "do_not_call"
        elif level == "not_interested":
            lead.status = "not_interested"
        elif call.agent_outcome == "callback" or call.callback_requested_at:
            lead.status = "callback"
        else:
            lead.status = "contacted"

    if cl:
        if lead and lead.status == "interested":
            # Prospect responded positively: AI stops; the client's team owns the follow-up.
            cl.status, cl.outcome, cl.next_attempt_at = "handed_off", "interested", None
        elif lead and lead.status in ("not_interested", "do_not_call"):
            cl.status, cl.outcome, cl.next_attempt_at = "completed", lead.status, None
        elif call.callback_requested_at:
            cl.status, cl.outcome = "callback_scheduled", "callback"
            cl.callback_at = cl.next_attempt_at = call.callback_requested_at
        else:
            cl.status, cl.outcome, cl.next_attempt_at = "completed", level, None
    elif call.callback_requested_at and not call.retry_cancelled and call.channel == "phone":
        # A "Call now" has no enrolment to carry the callback, so the call holds it. The
        # prospect named this time, so it stands even outside normal calling hours —
        # promising a call and never placing it is worse than calling late. A browser
        # test call is practice: the dialler never honours a callback asked for there
        # (response_blocks_call), so none is written down or announced.
        call.next_retry_at = call.callback_requested_at

    if lead and lead.status == "interested" and not already_interested:
        who = lead.prospect_name or lead.company_name or "A prospect"
        notify(db, call.tenant_id, "prospect.hot", f"🔥 {who} is interested",
               call.next_best_action or "Follow up personally — the AI has handed this prospect to your team.",
               f"/calls/{call.id}")
        audit(db, "prospect.handed_off", tenant_id=call.tenant_id, target_type="lead", target_id=lead.id,
              detail={"call_id": call.id, "interest_score": call.interest_score})
        tenant = await db.get(Tenant, call.tenant_id)
        if tenant:
            lead_d, call_d = lead_out(lead), call_out(call, include_transcript=False)
            queue(db, tenant, "prospect.interested", {"lead": lead_d, "call": call_d}, lead=lead_d, call=call_d,
                  crms=await crm.stored_connected(db, tenant))
    elif call.callback_requested_at and lead and call.channel == "phone":
        notify(db, call.tenant_id, "call.callback", f"Callback scheduled with {lead.prospect_name or lead.company_name or 'prospect'}",
               f"The AI will call back at {call.callback_requested_at.isoformat()} (UTC).", f"/calls/{call.id}")


def schedule_retry(cl: CampaignLead, campaign: Optional[Campaign], outcome: str,
                   lead: Optional[Lead] = None) -> None:
    """No answer / busy / unreachable / voicemail / failure: retry until reached or attempts run out.

    Busy, no answer and unreachable wait the follow-up policy's own intervals, moved
    into calling hours; voicemail and our own failures keep the campaign interval.
    """
    from app.services import followup  # followup reads call records this module writes

    max_attempts = campaign.max_attempts if campaign else 1
    interval = campaign.retry_interval_minutes if campaign else 120
    cl.outcome = outcome
    if cl.attempts < max_attempts:
        cl.status = ("failed" if outcome == "unreachable" else
                     outcome if outcome in ("no_answer", "busy", "failed", "voicemail") else "no_answer")
        cl.next_attempt_at = (followup.retry_time(outcome, utcnow(), campaign, lead)
                              if followup.policy_applies(outcome) else utcnow() + timedelta(minutes=interval))
    else:
        cl.status, cl.next_attempt_at = "unreachable", None


async def planned_retry_at(db: AsyncSession, call: Call):
    """When this call would next be retried, if it goes unanswered right now.

    Worked out before the retry is actually scheduled so the voicemail can name a
    real time — "I'll try again at 4:10pm" is a reason to expect the call, where
    "we'll try again soon" is noise.
    """
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    if call.campaign_lead_id:
        cl = await db.get(CampaignLead, call.campaign_lead_id)
        campaign = await db.get(Campaign, call.campaign_id) if call.campaign_id else None
        if not cl or not campaign or cl.attempts >= campaign.max_attempts:
            return None
        # The engine will not dial outside the campaign's window, so announcing a time
        # outside it would promise a call that does not happen then.
        tz = ((lead.timezone if lead and campaign.respect_lead_timezone else None)
              or campaign.default_timezone or "UTC")
        return next_time_within_window(utcnow() + timedelta(minutes=campaign.retry_interval_minutes),
                                       tz, campaign.window_start, campaign.window_end)
    if call.retry_cancelled or call.attempt_number >= settings.call_max_attempts:
        return None
    due = utcnow() + timedelta(minutes=settings.call_retry_minutes)
    return next_time_within_window(due, (lead.timezone if lead else None) or "UTC")


def schedule_call_retry(call: Call, lead: Optional[Lead] = None, outcome: Optional[str] = None) -> None:
    """A "Call now" nobody answered is retried on the platform's default schedule.

    Campaign calls are retried through their CampaignLead, which counts attempts
    against the campaign's own rules. A call placed outside a campaign has no such
    record, so the attempt count lives on the call itself. Busy, no answer and
    unreachable follow the missed-call policy's intervals and calling hours.
    """
    from app.services import followup  # followup reads call records this module writes

    if call.retry_cancelled or call.attempt_number >= settings.call_max_attempts:
        call.next_retry_at = None
        return
    if followup.policy_applies(outcome):
        call.next_retry_at = followup.retry_time(outcome, utcnow())
        return
    due = utcnow() + timedelta(minutes=settings.call_retry_minutes)
    call.next_retry_at = next_time_within_window(due, (lead.timezone if lead else None) or "UTC")


async def analyze_call_background(call_id: str) -> None:
    async with SessionLocal() as db:
        call = await db.get(Call, call_id)
        if not call or call.analyzed:
            return
        await analyze_call(db, call)
        await db.commit()
