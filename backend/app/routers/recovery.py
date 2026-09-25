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
    if not body.paused and (workflow.next_followup_at is None
                            or (workflow.status == "pending_email" and not workflow.initial_email_sent_at)):
        # The first email is overdue by the time anyone resumes it, and a pause
        # used to push its timer back an hour, so send it on the next tick.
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
    if workflow.status == "pending_email" and not workflow.initial_email_sent_at:
        # Nothing has reached the prospect yet, so a follow-up would refer to an
        # email they never got: send the first one instead.
        queued = (await db.execute(select(EmailMessage).where(
            EmailMessage.workflow_id == workflow.id,
            EmailMessage.message_type == "recovery_initial"))).scalars().first()
        if queued and queued.delivery_status == "queued" and queued.attempts:
            # A send already failed and is waiting out its backoff: try it again now,
            # through the outbox, so it still leaves at most once.
            queued.next_attempt_at = utcnow()
            audit(db, "recovery.initial_retried", tenant_id=current.tenant_id, actor_user_id=current.user.id,
                  actor_email=current.user.email, target_type="lead", target_id=lead.id,
                  detail={"workflowId": workflow.id, "messageId": queued.id})
            await db.commit()
            return _workflow_out(workflow)
        if queued:
            raise HTTPException(400, "The first email is already on its way")
        await recovery_runner.send_initial(db, workflow, lead, campaign, config)
        audit(db, "recovery.initial_forced", tenant_id=current.tenant_id, actor_user_id=current.user.id,
              actor_email=current.user.email, target_type="lead", target_id=lead.id,
              detail={"workflowId": workflow.id})
        await db.commit()
        return _workflow_out(workflow)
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
        # Review and self-service answering, so the funnel shows where the
        # automation stopped to ask rather than only where it finished.
        "awaitingApproval": len([w for w in workflows if w.status == "awaiting_approval"]),
        "pendingApprovals": len([m for m in messages if m.direction == "outbound"
                                 and m.approval_status == "pending"]),
        "questionsAnswered": len([m for m in messages if m.message_type == "recovery_faq_answer"
                                  and m.delivery_status in ("sent", "delivered")]),
    }


# ── Human approval queue ─────────────────────────────────────────────────────
#
# A draft is an `email_messages` row parked at `approval_status="pending"`, not a
# separate object: approving it hands the same row to the outbox that sends
# everything else, so an approved draft cannot take a second send path and
# cannot be delivered twice. Every action here is a person overruling or
# releasing the automation, so every action is audited with who did it.


async def _get_draft(db: AsyncSession, current: CurrentUser, message_id: str) -> EmailMessage:
    """Load one draft, 404ing on a tenant mismatch like every other loader here."""
    message = await db.get(EmailMessage, message_id)
    if not message or message.tenant_id != current.tenant_id:
        raise HTTPException(404, "Draft not found")
    if message.direction != "outbound":
        raise HTTPException(404, "Draft not found")
    return message


def _draft_out(m: EmailMessage, lead: Optional[Lead]) -> dict[str, Any]:
    return {
        "id": m.id,
        "leadId": m.lead_id,
        "leadName": (lead.prospect_name or lead.company_name or "") if lead else "",
        "leadCompany": (lead.company_name or "") if lead else "",
        "workflowId": m.workflow_id,
        "campaignId": m.campaign_id,
        "messageType": m.message_type,
        "authoredBy": m.authored_by,
        "toEmail": m.to_email,
        "subject": m.subject,
        "body": m.body_text,
        "approvalStatus": m.approval_status,
        "approvedByUserId": m.approved_by_user_id,
        "approvedAt": m.approved_at,
        "reviewNote": m.review_note or "",
        # What stored knowledge an AI answer leaned on, so the reviewer can check
        # the claim rather than take the model's word for it.
        "answerSources": list(m.answer_sources or []),
        "deliveryStatus": m.delivery_status,
        "createdAt": m.created_at,
    }


async def _pending_count(db: AsyncSession, tenant_id: str) -> int:
    rows = (await db.execute(select(EmailMessage.id).where(
        EmailMessage.tenant_id == tenant_id,
        EmailMessage.direction == "outbound",
        EmailMessage.approval_status == "pending"))).scalars().all()
    return len(rows)


@router.get("/approvals")
async def list_approvals(status: str = "pending", limit: int = 50,
                         current: CurrentUser = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """AI-written drafts waiting on a person, oldest first so the queue drains in order."""
    if status not in ("pending", "approved", "rejected"):
        raise HTTPException(400, "status must be pending, approved or rejected")
    drafts = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == current.tenant_id,
        EmailMessage.direction == "outbound",
        EmailMessage.approval_status == status,
    ).order_by(EmailMessage.created_at).limit(max(1, min(limit, 200))))).scalars().all()

    leads: dict[str, Optional[Lead]] = {}
    for draft in drafts:
        if draft.lead_id and draft.lead_id not in leads:
            leads[draft.lead_id] = await db.get(Lead, draft.lead_id)
    return {
        "drafts": [_draft_out(d, leads.get(d.lead_id or "")) for d in drafts],
        "pendingCount": await _pending_count(db, current.tenant_id),
    }


@router.get("/approvals/{message_id}")
async def get_approval(message_id: str, current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """One draft, with the conversation it belongs to so the reviewer has context."""
    draft = await _get_draft(db, current, message_id)
    lead = await db.get(Lead, draft.lead_id) if draft.lead_id else None
    thread: list[EmailMessage] = []
    if draft.workflow_id:
        thread = list((await db.execute(select(EmailMessage).where(
            EmailMessage.tenant_id == current.tenant_id,
            EmailMessage.workflow_id == draft.workflow_id,
            EmailMessage.id != draft.id,
        ).order_by(EmailMessage.created_at))).scalars().all())
    return {"draft": _draft_out(draft, lead), "thread": [_message_out(m, None) for m in thread]}


class DraftEditBody(BaseModel):
    subject: str = Field(min_length=1, max_length=400)
    body: str = Field(min_length=1, max_length=8000)


@router.patch("/approvals/{message_id}")
async def edit_approval(message_id: str, body: DraftEditBody,
                        current: CurrentUser = Depends(get_current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Rewrite a draft before releasing it.

    An edited draft is recorded as the person's words, not the model's, so the
    lead history never credits the AI with a sentence a human wrote.
    """
    draft = await _get_draft(db, current, message_id)
    if draft.approval_status != "pending":
        raise HTTPException(400, "Only a draft still awaiting approval can be edited")

    subject_before, body_before = draft.subject, draft.body_text
    draft.subject = body.subject[:500]
    draft.body_text = body.body
    draft.authored_by = "user"
    audit(db, "recovery.draft_edited", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=draft.lead_id,
          detail={"messageId": draft.id, "workflowId": draft.workflow_id,
                  "subjectChanged": subject_before != draft.subject,
                  "bodyChanged": body_before != draft.body_text})
    await db.commit()
    lead = await db.get(Lead, draft.lead_id) if draft.lead_id else None
    return _draft_out(draft, lead)


class DraftDecisionBody(BaseModel):
    note: str = Field(default="", max_length=300)


@router.post("/approvals/{message_id}/approve")
async def approve_draft(message_id: str, body: Optional[DraftDecisionBody] = None,
                        current: CurrentUser = Depends(get_current_user),
                        db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Release the draft to the outbox and restart the sequence clock."""
    draft = await _get_draft(db, current, message_id)
    if draft.approval_status != "pending":
        raise HTTPException(400, "This draft has already been decided")
    if await recovery.is_suppressed(db, draft.tenant_id, draft.to_email):
        # Between writing and approving, the prospect may have opted out.
        raise HTTPException(400, "This prospect asked not to be emailed again")

    draft.approval_status = "approved"
    draft.approved_by_user_id = current.user.id
    draft.approved_at = utcnow()
    draft.review_note = (body.note if body else "")[:300]
    # Hand it to the outbox exactly as an automatic send would be handed over.
    draft.delivery_status = "queued"
    draft.next_attempt_at = utcnow()

    workflow = await db.get(RecoveryWorkflow, draft.workflow_id) if draft.workflow_id else None
    if workflow and workflow.status == "awaiting_approval":
        workflow.status = "pending_email" if draft.message_type == "recovery_initial" else "waiting_reply"
    audit(db, "recovery.draft_approved", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=draft.lead_id,
          detail={"messageId": draft.id, "workflowId": draft.workflow_id,
                  "messageType": draft.message_type, "note": draft.review_note})
    await db.commit()
    lead = await db.get(Lead, draft.lead_id) if draft.lead_id else None
    return _draft_out(draft, lead)


@router.post("/approvals/{message_id}/reject")
async def reject_draft(message_id: str, body: Optional[DraftDecisionBody] = None,
                       current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Discard the draft and give the lead back to a person.

    The row is kept rather than deleted: what the AI proposed, and that somebody
    refused it, is part of the lead history.
    """
    draft = await _get_draft(db, current, message_id)
    if draft.approval_status != "pending":
        raise HTTPException(400, "This draft has already been decided")

    draft.approval_status = "rejected"
    draft.approved_by_user_id = current.user.id
    draft.approved_at = utcnow()
    draft.review_note = (body.note if body else "")[:300]
    draft.delivery_status = "failed"
    draft.next_attempt_at = None
    draft.last_error = "Rejected in review"

    workflow = await db.get(RecoveryWorkflow, draft.workflow_id) if draft.workflow_id else None
    if workflow and workflow.status not in recovery.TERMINAL_STATUSES:
        lead_for_handover = await db.get(Lead, workflow.lead_id)
        recovery.mark_handover(db, workflow, lead_for_handover, recovery.HANDOVER_MANUAL)
    audit(db, "recovery.draft_rejected", tenant_id=current.tenant_id, actor_user_id=current.user.id,
          actor_email=current.user.email, target_type="lead", target_id=draft.lead_id,
          detail={"messageId": draft.id, "workflowId": draft.workflow_id,
                  "messageType": draft.message_type, "note": draft.review_note})
    await db.commit()
    lead = await db.get(Lead, draft.lead_id) if draft.lead_id else None
    return _draft_out(draft, lead)
