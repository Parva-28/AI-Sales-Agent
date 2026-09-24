"""
Recovery: what the workspace can see and change about a call-drop sequence.

Read endpoints hang off the lead, because that is where a user is when they care
about this. Every write is a deliberate human override of the automation, so
each one is audited and each one states plainly what it stopped.

Tenant isolation follows the pattern used everywhere else: load through a helper
that 404s on a mismatch, and never trust an id from the client.
"""

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit
from app.core.security import CurrentUser, get_current_user
from app.db import get_db
from app.models.db_models import (EmailMessage, EmailReplyAnalysis, Lead, RecoveryWorkflow, utcnow)
from app.services import recovery, recovery_email, recovery_runner

router = APIRouter(prefix="/recovery", tags=["recovery"])


async def _get_lead(db: AsyncSession, current: CurrentUser, lead_id: str) -> Lead:
    lead = await db.get(Lead, lead_id)
    if not lead or lead.tenant_id != current.tenant_id:
        raise HTTPException(404, "Lead not found")
    return lead


async def _get_workflow(db: AsyncSession, current: CurrentUser, workflow_id: str) -> RecoveryWorkflow:
    workflow = await db.get(RecoveryWorkflow, workflow_id)
    if not workflow or workflow.tenant_id != current.tenant_id:
        raise HTTPException(404, "Recovery workflow not found")
    return workflow


def _message_out(m: EmailMessage, analysis: Optional[EmailReplyAnalysis]) -> dict[str, Any]:
    return {
        "id": m.id,
        "direction": m.direction,
        "messageType": m.message_type,
        "followupNumber": m.followup_number,
        "authoredBy": m.authored_by,
        "fromEmail": m.from_email,
        "toEmail": m.to_email,
        "subject": m.subject,
        "body": m.body_text,
        "deliveryStatus": m.delivery_status,
        "lastError": m.last_error or None,
        "sentAt": m.sent_at,
        "receivedAt": m.received_at,
        "createdAt": m.created_at,
        "analysis": None if not analysis else {
            "intent": analysis.intent,
            "sentiment": analysis.sentiment,
            "confidence": round(analysis.confidence, 3),
            "interested": analysis.interested,
            "callbackRequested": analysis.callback_requested,
            "requestedTimeText": analysis.requested_datetime_text or None,
            "resolvedCallbackAt": analysis.resolved_callback_at,
            "timezone": analysis.timezone,
            "requiresHuman": analysis.requires_human,
            "isAutoReply": analysis.is_auto_reply,
            "summary": analysis.summary,
            "questions": analysis.questions or [],
        },
    }


def _workflow_out(w: RecoveryWorkflow) -> dict[str, Any]:
    return {
        "id": w.id,
        "leadId": w.lead_id,
        "campaignId": w.campaign_id,
        "callId": w.call_id,
        "status": w.status,
        "paused": w.paused,
        "triggerReason": w.trigger_reason,
        "disconnectSeconds": w.disconnect_seconds,
        "sequenceNumber": w.sequence_number,
        "initialEmailSentAt": w.initial_email_sent_at,
        "followupCount": w.followup_count,
        "nextFollowupAt": w.next_followup_at,
        "lastReplyAt": w.last_reply_at,
        "replyIntent": w.reply_intent,
        "replyConfidence": round(w.reply_confidence, 3),
        "replySummary": w.reply_summary,
        "callbackAt": w.callback_at,
        "callbackTimezone": w.callback_timezone,
        "callbackCallId": w.callback_call_id,
        "handoverReason": w.handover_reason,
        "lastError": w.last_error or None,
        "createdAt": w.created_at,
        "completedAt": w.completed_at,
    }


@router.get("/leads/{lead_id}")
async def lead_recovery(lead_id: str, current: CurrentUser = Depends(get_current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """The recovery sequence and full email conversation for one lead."""
    lead = await _get_lead(db, current, lead_id)
    workflow = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == lead.tenant_id, RecoveryWorkflow.lead_id == lead.id,
    ).order_by(RecoveryWorkflow.created_at.desc()))).scalars().first()

    messages = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == lead.tenant_id, EmailMessage.lead_id == lead.id,
    ).order_by(EmailMessage.created_at))).scalars().all()
    analyses = {a.email_message_id: a for a in (await db.execute(select(EmailReplyAnalysis).where(
        EmailReplyAnalysis.tenant_id == lead.tenant_id))).scalars().all()}

    return {
        "workflow": _workflow_out(workflow) if workflow else None,
        "messages": [_message_out(m, analyses.get(m.id)) for m in messages],
        "attentionReason": lead.attention_reason,
        "emailSuppressed": await recovery.is_suppressed(db, lead.tenant_id, lead.email or ""),
    }


class PauseBody(BaseModel):
    paused: bool


@router.post("/workflows/{workflow_id}/pause")
async def pause(workflow_id: str, body: PauseBody, current: CurrentUser = Depends(get_current_user),
                db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Hold or release the automated sequence without losing its state."""
    workflow = await _get_workflow(db, current, workflow_id)
    if workflow.status in recovery.TERMINAL_STATUSES:
        raise HTTPException(400, "This recovery sequence has already finished")
    workflow.paused = body.paused
    if not body.paused and workflow.next_followup_at is None:
        workflow.next_followup_at = utcnow()
    audit(db, "recovery.paused" if body.paused else "recovery.resumed", tenant_id=current.tenant_id,
          actor_user_id=current.user.id, actor_email=current.user.email,
          target_type="lead", target_id=workflow.lead_id, detail={"workflowId": workflow.id})
    await db.commit()
    return _workflow_out(workflow)


@router.post("/workflows/{workflow_id}/cancel")
async def cancel(workflow_id: str, current: CurrentUser = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Stop the sequence for good and give the lead back to the user."""
    workflow = await _get_workflow(db, current, workflow_id)
    lead = await db.get(Lead, workflow.lead_id)
    workflow.status = "cancelled"
    workflow.next_followup_at = None
    workflow.callback_at = None
    workflow.completed_at = utcnow()
    if lead and lead.status not in ("do_not_call", "interested", "not_interested"):
        lead.status = "handed_off"
        lead.attention_reason = recovery.HANDOVER_MANUAL
    audit(db, "recovery.cancelled", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=workflow.lead_id,
          detail={"workflowId": workflow.id})
    await db.commit()
    return _workflow_out(workflow)


@router.post("/workflows/{workflow_id}/send-followup")
async def send_followup_now(workflow_id: str, current: CurrentUser = Depends(get_current_user),
                            db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Send the next follow-up immediately rather than waiting for the timer."""
    workflow = await _get_workflow(db, current, workflow_id)
    if workflow.status in recovery.TERMINAL_STATUSES:
        raise HTTPException(400, "This recovery sequence has already finished")
    lead = await db.get(Lead, workflow.lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    if await recovery.is_suppressed(db, workflow.tenant_id, lead.email or ""):
        raise HTTPException(400, "This prospect asked not to be emailed again")

    campaign = None
    if workflow.campaign_id:
        from app.models.db_models import Campaign
        campaign = await db.get(Campaign, workflow.campaign_id)
    config = recovery.resolve_settings(campaign)
    if workflow.followup_count >= config.max_followups:
        raise HTTPException(400, "Every automated follow-up for this sequence has been used")

    await recovery_runner.send_followup(db, workflow, lead, campaign, config)
    audit(db, "recovery.followup_forced", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={"workflowId": workflow.id, "followup": workflow.followup_count + 1})
    await db.commit()
    return _workflow_out(workflow)


class ReplyBody(BaseModel):
    subject: str = Field(min_length=1, max_length=400)
    body: str = Field(min_length=1, max_length=8000)


@router.post("/workflows/{workflow_id}/reply")
async def manual_reply(workflow_id: str, body: ReplyBody,
                       current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Send a message the user wrote, inside the existing thread."""
    workflow = await _get_workflow(db, current, workflow_id)
    lead = await db.get(Lead, workflow.lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    if await recovery.is_suppressed(db, workflow.tenant_id, lead.email or ""):
        raise HTTPException(400, "This prospect asked not to be emailed again")

    last = (await db.execute(select(EmailMessage).where(
        EmailMessage.workflow_id == workflow.id).order_by(EmailMessage.created_at.desc()))).scalars().first()
    message = await recovery_email.queue_message(
        db, workflow, lead, subject=body.subject, body=body.body, message_type="manual",
        followup_number=workflow.followup_count, authored_by="user",
        in_reply_to=last.message_id if last else None,
        thread_root_id=(last.thread_root_id or last.message_id) if last else None)
    if not message:
        raise HTTPException(400, "This lead has no usable email address")
    # A person has taken over the conversation; the automation stops nudging.
    workflow.next_followup_at = None
    audit(db, "recovery.manual_reply", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={"workflowId": workflow.id, "messageId": message.id})
    await db.commit()
    return {"id": message.id}


class CallbackBody(BaseModel):
    # Local wall-clock time plus the zone it is written in, the same shape the
    # campaign scheduler uses. Never a bare instant.
    at: str = Field(description="YYYY-MM-DD HH:MM in the prospect's local time")
    timezone: str = "UTC"


@router.post("/workflows/{workflow_id}/callback")
async def set_callback(workflow_id: str, body: CallbackBody,
                       current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Book or move the callback by hand."""
    from app.services.voice_agent import parse_callback

    workflow = await _get_workflow(db, current, workflow_id)
    lead = await db.get(Lead, workflow.lead_id)
    when = parse_callback(body.at, body.timezone)
    if not when:
        raise HTTPException(400, "Use the format YYYY-MM-DD HH:MM")
    if when <= utcnow():
        raise HTTPException(400, "Choose a time in the future")

    workflow.callback_at = when
    workflow.callback_timezone = body.timezone
    workflow.callback_call_id = None
    workflow.status = "callback_scheduled"
    workflow.next_followup_at = None
    if lead and lead.status not in ("do_not_call", "not_interested"):
        lead.status = "callback"
    audit(db, "recovery.callback_set", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=workflow.lead_id,
          detail={"workflowId": workflow.id, "at": when.isoformat(), "timezone": body.timezone})
    await db.commit()
    return _workflow_out(workflow)


class SuppressBody(BaseModel):
    reason: str = "manual"


@router.post("/leads/{lead_id}/do-not-email")
async def do_not_email(lead_id: str, body: SuppressBody,
                       current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Add this lead's address to the workspace's do-not-email list."""
    lead = await _get_lead(db, current, lead_id)
    email = recovery.usable_email(lead.email)
    if not email:
        raise HTTPException(400, "This lead has no email address")
    await recovery.suppress(db, lead.tenant_id, email, body.reason or "manual")

    workflow = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == lead.tenant_id, RecoveryWorkflow.lead_id == lead.id,
        RecoveryWorkflow.status.not_in(recovery.TERMINAL_STATUSES)))).scalars().first()
    if workflow:
        workflow.status = "opted_out"
        workflow.next_followup_at = None
        workflow.callback_at = None
        workflow.completed_at = utcnow()
    audit(db, "recovery.do_not_email", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={"reason": body.reason})
    await db.commit()
    return {"suppressed": True}


@router.get("/stats")
async def stats(days: int = 30, current: CurrentUser = Depends(get_current_user),
                db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Recovery funnel for the workspace.

    Every outcome is counted, including the ones that went nowhere — a recovery
    rate that quietly excluded refusals and bounces would not be worth showing.
    """
    from datetime import timedelta

    since = utcnow() - timedelta(days=max(1, min(days, 365)))
    workflows = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.tenant_id == current.tenant_id,
        RecoveryWorkflow.created_at >= since))).scalars().all()
    messages = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == current.tenant_id,
        EmailMessage.created_at >= since))).scalars().all()

    sent = [m for m in messages if m.direction == "outbound" and m.delivery_status in ("sent", "delivered")]
    replies = [m for m in messages if m.direction == "inbound"]
    positive = [w for w in workflows if w.reply_intent in
                ("POSITIVE", "CALLBACK_TIME_PROVIDED", "INTERESTED_BUT_NO_TIME")]
    scheduled = [w for w in workflows if w.callback_at is not None]

    eligible = len(workflows)
    recovered = len({w.lead_id for w in workflows if w.callback_at or w.reply_intent in
                     ("POSITIVE", "CALLBACK_TIME_PROVIDED")})
    return {
        "immediateDrops": eligible,
        "emailsSent": len(sent),
        "replies": len(replies),
        "replyRate": round(len(replies) / eligible * 100, 1) if eligible else 0.0,
        "positiveReplies": len(positive),
        "callbacksScheduled": len(scheduled),
        "recoveredLeads": recovered,
        "recoveryRate": round(recovered / eligible * 100, 1) if eligible else 0.0,
        "noResponse": len([w for w in workflows if w.status == "no_response"]),
        "optedOut": len([w for w in workflows if w.status == "opted_out"]),
        "bounced": len([w for w in workflows if w.status == "bounced"]),
        "needsHuman": len([w for w in workflows if w.status == "needs_human"]),
    }
