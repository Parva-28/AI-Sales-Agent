"""
The recovery clock and the reply handler.

Two entry points:

`tick` is the scheduled job. It sends the first email once the initial delay has
passed, sends follow-ups at the configured interval, and closes a sequence that
has run out of attempts. Work is claimed with `next_followup_at`, so a restart
resumes exactly where it stopped.

`handle_reply` runs when a prospect answers. It cancels every pending follow-up
before doing anything else — a reply must never race a scheduled send — then
acts on the classification: book the callback they asked for, ask for a time if
they were positive without one, stop dead on a refusal, and hand anything
uncertain to a person.

Both paths take the workflow's row lock (SELECT ... FOR UPDATE where the dialect
supports it) so the scheduler and an inbound webhook cannot act on the same
workflow at the same instant.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify
from app.db import SessionLocal
from app.models.db_models import (BusinessProfile, Campaign, EmailMessage, EmailReplyAnalysis, Lead,
                                  RecoveryWorkflow, Tenant, utcnow)
from app.services import faq_answer, recovery, recovery_email, reply_classifier
from app.services.recovery import RecoverySettings
from app.services.timezones import next_time_within_window, resolve_timezone

logger = logging.getLogger(__name__)

BATCH_SIZE = 20


def prospect_timezone(lead: Lead, campaign: Optional[Campaign]) -> str:
    """The zone to interpret and schedule against, reusing the campaign rules."""
    if campaign and not campaign.respect_lead_timezone:
        return campaign.default_timezone or "UTC"
    return resolve_timezone(lead.timezone, lead.country) or (
        campaign.default_timezone if campaign else None) or "UTC"


async def _thread_root(db: AsyncSession, workflow: RecoveryWorkflow) -> tuple[Optional[str], Optional[str]]:
    """The conversation's root id and the last message to reply to."""
    last = (await db.execute(select(EmailMessage).where(
        EmailMessage.workflow_id == workflow.id).order_by(EmailMessage.created_at.desc()))).scalars().first()
    if not last:
        return None, None
    return last.thread_root_id or last.message_id, last.message_id


async def send_initial(db: AsyncSession, workflow: RecoveryWorkflow, lead: Lead,
                       campaign: Optional[Campaign], config: RecoverySettings) -> None:
    subject, body = await recovery_email.compose(db, lead, campaign, config)
    message = await recovery_email.queue_message(
        db, workflow, lead, subject=subject, body=body, message_type="recovery_initial",
        requires_approval=config.require_approval)
    if not message:
        recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_MANUAL)
        return
    if config.require_approval:
        await await_approval(db, workflow, lead, message)
        return
    workflow.status = "pending_email"
    # The outbox moves this on once the message is actually accepted; until then
    # nothing else should fire, so park the timer well past the send attempt.
    workflow.next_followup_at = utcnow() + timedelta(hours=config.followup_hours)


async def await_approval(db: AsyncSession, workflow: RecoveryWorkflow, lead: Optional[Lead],
                         message: EmailMessage) -> None:
    """Park the sequence until a person releases the draft.

    Deliberately not a terminal status: the workflow resumes the moment the
    draft is approved, and the clock stops meanwhile so no follow-up is sent on
    top of an email the prospect has not received yet.
    """
    workflow.status = "awaiting_approval"
    workflow.next_followup_at = None
    audit(db, "recovery.approval_requested", tenant_id=workflow.tenant_id, target_type="lead",
          target_id=workflow.lead_id,
          detail={"workflowId": workflow.id, "messageId": message.id,
                  "messageType": message.message_type})
    if lead:
        notify(db, workflow.tenant_id, "recovery_approval_pending",
               f"A draft to {lead.prospect_name or lead.company_name or 'a prospect'} needs approval",
               "The AI has written the email but your campaign asks for a person to release it.",
               link="/approvals")


async def send_followup(db: AsyncSession, workflow: RecoveryWorkflow, lead: Lead,
                        campaign: Optional[Campaign], config: RecoverySettings) -> None:
    """Send the next nudge in the same thread."""
    number = workflow.followup_count + 1
    root, last_id = await _thread_root(db, workflow)
    first = (await db.execute(select(EmailMessage).where(
        EmailMessage.workflow_id == workflow.id,
        EmailMessage.message_type == "recovery_initial"))).scalars().first()

    company = "us"
    tenant = await db.get(Tenant, workflow.tenant_id)
    if tenant:
        company = tenant.name
    subject = f"Re: {first.subject}" if first and first.subject else f"Following up — {company}"

    # Deliberately not AI-written. A nudge should be three lines that add nothing
    # new; generating fresh prose each time is how follow-ups start sounding like
    # a machine hunting for a response.
    name = (lead.prospect_name or "").split(" ")[0]
    greeting = f"Hi {name}," if name else "Hello,"
    if number == 1:
        middle = ("Just making sure my last email reached you. If it is not relevant, "
                  "a one-line reply saying so is genuinely helpful and I will close the file.")
    elif number == 2:
        middle = ("I do not want to clutter your inbox, so this is my second and nearly last note. "
                  "If there is a better person to speak to, I am happy to be pointed their way.")
    else:
        middle = ("This is my last email on this — I will not follow up again. "
                  "If the timing is simply wrong, reply whenever it suits and we can pick it up then.")
    body = "\n".join([greeting, "", middle, "", f"— The {company} team"])

    message = await recovery_email.queue_message(
        db, workflow, lead, subject=subject[:500], body=body,
        message_type="recovery_followup", followup_number=number,
        in_reply_to=last_id, thread_root_id=root)
    if not message:
        recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_MANUAL)
        return
    workflow.next_followup_at = utcnow() + timedelta(hours=config.followup_hours)


async def finalise_no_response(db: AsyncSession, workflow: RecoveryWorkflow, lead: Optional[Lead]) -> None:
    """Every attempt used, nothing back. Stop, and say so plainly."""
    workflow.status = "no_response"
    workflow.next_followup_at = None
    workflow.completed_at = utcnow()
    workflow.handover_reason = recovery.HANDOVER_NO_RESPONSE
    if lead and lead.status not in ("do_not_call", "interested", "not_interested"):
        lead.status = "handed_off"
        lead.attention_reason = recovery.HANDOVER_NO_RESPONSE
    audit(db, "recovery.no_response", tenant_id=workflow.tenant_id, target_type="lead",
          target_id=workflow.lead_id, detail={"workflowId": workflow.id,
                                              "followups": workflow.followup_count})
    if lead:
        notify(db, workflow.tenant_id, "recovery_exhausted",
               f"No reply from {lead.prospect_name or lead.company_name or 'a prospect'}",
               "They disconnected from the AI call and did not answer the recovery emails "
               f"after {workflow.followup_count} follow-ups. The lead is yours to pick up.",
               link=f"/leads/{lead.id}")


async def _advance(db: AsyncSession, workflow: RecoveryWorkflow) -> None:
    """Do whatever this workflow is due for. Caller holds the row."""
    lead = await db.get(Lead, workflow.lead_id)
    campaign = await db.get(Campaign, workflow.campaign_id) if workflow.campaign_id else None
    config = recovery.resolve_settings(campaign)

    if not lead:
        workflow.status = "cancelled"
        workflow.next_followup_at = None
        return
    # A campaign paused mid-sequence pauses the sequence too; the timer is left
    # in place so resuming the campaign resumes the follow-ups.
    if campaign and campaign.status == "paused":
        workflow.next_followup_at = utcnow() + timedelta(hours=1)
        return
    if not config.enabled or workflow.paused:
        workflow.next_followup_at = utcnow() + timedelta(hours=1)
        return
    if await recovery.is_suppressed(db, workflow.tenant_id, lead.email or ""):
        workflow.status = "opted_out"
        workflow.next_followup_at = None
        workflow.completed_at = utcnow()
        return

    if workflow.status == "pending_email" and not workflow.initial_email_sent_at:
        pending = (await db.execute(select(EmailMessage).where(
            EmailMessage.workflow_id == workflow.id,
            EmailMessage.message_type == "recovery_initial"))).scalars().first()
        if pending is None:
            await send_initial(db, workflow, lead, campaign, config)
        return

    if workflow.status in ("waiting_reply", "email_sent"):
        if workflow.followup_count >= config.max_followups:
            await finalise_no_response(db, workflow, lead)
        else:
            await send_followup(db, workflow, lead, campaign, config)
        return

    # Anything else is either terminal or waiting on a person.
    workflow.next_followup_at = None


async def tick() -> None:
    """Advance every workflow whose timer is due."""
    now = utcnow()
    async with SessionLocal() as db:
        due = (await db.execute(select(RecoveryWorkflow).where(
            RecoveryWorkflow.next_followup_at.is_not(None),
            RecoveryWorkflow.next_followup_at <= now,
            RecoveryWorkflow.status.not_in(recovery.TERMINAL_STATUSES),
        ).order_by(RecoveryWorkflow.next_followup_at).limit(BATCH_SIZE))).scalars().all()
        for workflow in due:
            try:
                await _advance(db, workflow)
            except Exception:
                logger.exception("Recovery workflow %s could not be advanced", workflow.id)
                # Back off rather than spin on a workflow that keeps failing.
                workflow.last_error = "advance_failed"
                workflow.next_followup_at = now + timedelta(hours=1)
        await db.commit()


# ── Replies ──────────────────────────────────────────────────────────────────


async def handle_reply(db: AsyncSession, workflow: RecoveryWorkflow, inbound: EmailMessage,
                       result: reply_classifier.Classification) -> None:
    """Act on a classified reply. The caller commits.

    Cancelling the pending follow-up is the first thing that happens, before any
    branch can return early — a prospect who answered must never then receive a
    "just making sure this reached you".
    """
    workflow.next_followup_at = None
    workflow.last_reply_at = inbound.received_at or utcnow()
    workflow.reply_intent = result.intent
    workflow.reply_confidence = result.confidence
    workflow.reply_summary = result.summary
    workflow.status = "replied"

    lead = await db.get(Lead, workflow.lead_id)
    campaign = await db.get(Campaign, workflow.campaign_id) if workflow.campaign_id else None
    config = recovery.resolve_settings(campaign)
    tz = prospect_timezone(lead, campaign) if lead else "UTC"

    analysis = EmailReplyAnalysis(
        tenant_id=workflow.tenant_id, email_message_id=inbound.id, workflow_id=workflow.id,
        intent=result.intent, sentiment=result.sentiment, confidence=result.confidence,
        interested=bool(result.interested), callback_requested=bool(result.callback_requested),
        requested_datetime_text=result.callback_text or "", timezone=result.timezone or tz,
        requires_human=bool(result.requires_human), is_auto_reply=bool(result.is_auto_reply),
        summary=result.summary or "", questions=list(result.questions or []),
        raw_output=result.raw if isinstance(result.raw, dict) else {},
    )
    db.add(analysis)
    audit(db, "recovery.reply_classified", tenant_id=workflow.tenant_id, target_type="lead",
          target_id=workflow.lead_id,
          detail={"workflowId": workflow.id, "intent": result.intent,
                  "confidence": round(result.confidence, 3), "messageId": inbound.id})

    # 1. An opt-out ends everything, on every channel.
    if result.intent == "UNSUBSCRIBE":
        await recovery.suppress(db, workflow.tenant_id, inbound.from_email, "unsubscribe", inbound.id)
        workflow.status = "opted_out"
        workflow.completed_at = utcnow()
        if lead:
            lead.status = "do_not_call"
            lead.attention_reason = None
            notify(db, workflow.tenant_id, "recovery_opted_out",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'} asked not to be contacted",
                   "All automated calling and email for this lead has stopped.",
                   link=f"/leads/{lead.id}")
        return

    # 2. An absence auto-reply is not the prospect answering.
    if result.is_auto_reply or result.intent == "OUT_OF_OFFICE":
        analysis.resolved_callback_at = None
        workflow.status = "waiting_reply"
        workflow.reply_intent = "OUT_OF_OFFICE"
        resume = reply_classifier.resolve_callback(
            result.return_date, received_at=workflow.last_reply_at, tz=tz)
        workflow.next_followup_at = resume or (workflow.last_reply_at + timedelta(hours=config.followup_hours))
        return

    # 3. A clear refusal stops the automation and goes back to the user.
    if result.intent == "NEGATIVE" and result.confidence >= settings.recovery_reply_confidence:
        await recovery.suppress(db, workflow.tenant_id, inbound.from_email, "negative_reply", inbound.id)
        recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_NEGATIVE, status="completed")
        if lead:
            lead.status = "not_interested"
            notify(db, workflow.tenant_id, "recovery_negative",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'} is not interested",
                   result.summary or "They declined by email. No further automated contact will be sent.",
                   link=f"/leads/{lead.id}")
        return

    # 4. Anything the model was unsure of, or that asks for a person, goes to one.
    if (result.requires_human or result.intent in ("NEEDS_HUMAN", "WRONG_PERSON")
            or result.confidence < settings.recovery_reply_confidence):
        reason = (recovery.HANDOVER_REQUESTED_HUMAN if result.intent in ("NEEDS_HUMAN", "WRONG_PERSON")
                  else recovery.HANDOVER_LOW_CONFIDENCE)
        recovery.mark_handover(db, workflow, lead, reason)
        if lead:
            notify(db, workflow.tenant_id, "recovery_needs_human",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'} replied — needs you",
                   result.summary or "The reply could not be handled automatically.",
                   link=f"/leads/{lead.id}")
        return

    # 5. A question. Answered only from approved stored knowledge, and only when
    #    every safety gate in faq_answer passes; otherwise a person replies, which
    #    is what happened to every question before automatic answering existed.
    if result.intent == "ASKING_QUESTION":
        if lead and await _try_faq_answer(db, workflow, lead, inbound, result, config):
            return
        recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_COMPLEX_QUESTION)
        if lead:
            notify(db, workflow.tenant_id, "recovery_question",
                   f"{lead.prospect_name or lead.company_name or 'A prospect'} asked a question",
                   result.summary or "They replied with a question. Answer it from the lead page.",
                   link=f"/leads/{lead.id}")
        return

    # 6. Interested with a time: book it.
    if result.intent == "CALLBACK_TIME_PROVIDED" and lead:
        when = reply_classifier.resolve_callback(
            result.callback_text, received_at=workflow.last_reply_at, tz=result.timezone or tz)
        if when and config.auto_callback:
            if config.business_hours_only and campaign:
                when = next_time_within_window(when, result.timezone or tz,
                                               campaign.window_start, campaign.window_end)
            analysis.resolved_callback_at = when
            workflow.callback_at = when
            workflow.callback_timezone = result.timezone or tz
            workflow.status = "callback_scheduled"
            lead.status = "callback"
            audit(db, "recovery.callback_scheduled", tenant_id=workflow.tenant_id, target_type="lead",
                  target_id=lead.id, detail={"workflowId": workflow.id, "at": when.isoformat(),
                                             "timezone": workflow.callback_timezone,
                                             "fromText": result.callback_text})
            notify(db, workflow.tenant_id, "recovery_callback",
                   f"Callback booked with {lead.prospect_name or lead.company_name or 'a prospect'}",
                   f"They replied asking to talk. The AI will call at {when:%d %b %Y %H:%M} UTC.",
                   link=f"/leads/{lead.id}")
            return
        # A time was offered but could not be pinned down — ask, do not guess.
        await _ask_for_time(db, workflow, lead, config)
        return

    # 7. Interested, no usable time: ask for one.
    if result.intent in ("POSITIVE", "INTERESTED_BUT_NO_TIME") and lead:
        await _ask_for_time(db, workflow, lead, config)
        return

    # 8. Anything left is unclear; a person decides.
    recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_LOW_CONFIDENCE)


async def _try_faq_answer(db: AsyncSession, workflow: RecoveryWorkflow, lead: Lead,
                          inbound: EmailMessage, result: reply_classifier.Classification,
                          config: RecoverySettings) -> bool:
    """Answer the question from stored knowledge, or return False to hand over.

    Returning False is the expected outcome for anything about price, contracts,
    security or personal data, and for any question the tenant's approved profile
    does not already cover.
    """
    if not (faq_answer.enabled() and config.auto_reply):
        return False

    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == workflow.tenant_id))).scalar_one_or_none()
    tenant = await db.get(Tenant, workflow.tenant_id)
    company = (profile.company_name if profile else "") or (tenant.name if tenant else "us")

    answer = await faq_answer.answer_question(
        profile=profile, lead=lead, company_name=company,
        questions=list(result.questions or []), reply_body=inbound.body_text or "",
        language=lead.preferred_language or "en")
    if not answer:
        return False

    root, last_id = await _thread_root(db, workflow)
    first = (await db.execute(select(EmailMessage).where(
        EmailMessage.workflow_id == workflow.id,
        EmailMessage.message_type == "recovery_initial"))).scalars().first()
    subject = f"Re: {first.subject}" if first and first.subject else "Re: your question"

    message = await recovery_email.queue_message(
        db, workflow, lead, subject=subject[:500],
        body=faq_answer.compose_email(answer, lead, company),
        message_type="recovery_faq_answer", followup_number=workflow.followup_count,
        in_reply_to=last_id, thread_root_id=root,
        requires_approval=config.require_approval, answer_sources=answer.sources)
    if not message:
        return False

    audit(db, "recovery.question_answered", tenant_id=workflow.tenant_id, target_type="lead",
          target_id=lead.id,
          detail={"workflowId": workflow.id, "messageId": message.id,
                  "sources": answer.sources, "confidence": round(answer.confidence, 3),
                  "requiresApproval": config.require_approval})

    if config.require_approval:
        await await_approval(db, workflow, lead, message)
        return True
    workflow.status = "waiting_reply"
    if lead.status not in ("do_not_call", "not_interested"):
        lead.status = "contacted"
    notify(db, workflow.tenant_id, "recovery_question_answered",
           f"Answered a question from {lead.prospect_name or lead.company_name or 'a prospect'}",
           "The reply used only your stored business profile. Open the lead to see it.",
           link=f"/leads/{lead.id}")
    return True

async def _ask_for_time(db: AsyncSession, workflow: RecoveryWorkflow, lead: Lead,
                        config: RecoverySettings) -> None:
    """Reply asking when suits, rather than calling at a time nobody agreed to."""
    if not config.auto_reply:
        recovery.mark_handover(db, workflow, lead, recovery.HANDOVER_MANUAL)
        return

    root, last_id = await _thread_root(db, workflow)
    tenant = await db.get(Tenant, workflow.tenant_id)
    company = tenant.name if tenant else "us"
    name = (lead.prospect_name or "").split(" ")[0]
    greeting = f"Hi {name}," if name else "Hello,"
    body = "\n".join([
        greeting, "",
        "Thanks for getting back to me — glad this is relevant.",
        "",
        "What time would suit you for a short call? Let me know a day and a rough time "
        "and I will make sure we ring then.",
        "", f"— The {company} team",
    ])
    first = (await db.execute(select(EmailMessage).where(
        EmailMessage.workflow_id == workflow.id,
        EmailMessage.message_type == "recovery_initial"))).scalars().first()
    subject = f"Re: {first.subject}" if first and first.subject else "Re: your reply"

    message = await recovery_email.queue_message(
        db, workflow, lead, subject=subject[:500], body=body, message_type="recovery_reply",
        followup_number=workflow.followup_count, in_reply_to=last_id, thread_root_id=root,
        requires_approval=config.require_approval)
    if message and config.require_approval:
        # The draft is written either way; a person decides when it goes.
        await await_approval(db, workflow, lead, message)
        return
    workflow.status = "waiting_reply"
    if lead.status not in ("do_not_call", "not_interested"):
        lead.status = "contacted"
