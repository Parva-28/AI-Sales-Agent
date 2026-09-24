"""
Campaigns router — Calling Only / Leads + Calling campaigns with scheduling,
time-zone windows, retries, voicemail and recurrence.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit
from app.core.entitlements import ensure_calling
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import call_out, campaign_lead_out, campaign_out
from app.db import get_db
from app.models.db_models import BusinessProfile, Call, Campaign, CampaignLead, Lead, LeadSegment
from app.routers.lead_segments import LeadFilters
from app.routers.leads import _apply_filters
from app.services.campaign_engine import campaign_stats, enroll_leads, launch
from app.services.languages import LANGUAGES
from app.services.telephony import telephony_status
from app.services.timezones import valid_tz

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])


class CampaignIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    mode: str = Field(default="calling_only", pattern="^(calling_only|leads_and_calling)$")
    language: str = "en"
    agentName: str = "Rizzon"
    objective: str = ""
    qualifyingQuestions: list[str] = Field(default_factory=list)
    leadIds: list[str] = Field(default_factory=list)
    startAt: Optional[datetime] = None
    windowStart: str = Field(default="09:00", pattern=r"^\d{2}:\d{2}$")
    windowEnd: str = Field(default="18:00", pattern=r"^\d{2}:\d{2}$")
    respectLeadTimezone: bool = True
    defaultTimezone: str = "UTC"
    maxAttempts: int = Field(default=3, ge=1, le=10)
    retryIntervalMinutes: int = Field(default=120, ge=5, le=10080)
    voicemailEnabled: bool = True
    voicemailMessage: str = ""
    recurrence: str = Field(default="none", pattern="^(none|daily|weekly|monthly)$")
    autoEnrollMinFit: int = Field(default=75, ge=0, le=100)
    # Call-drop recovery. None keeps the platform default rather than freezing
    # today's value onto the campaign.
    recoveryEnabled: Optional[bool] = None
    recoveryDisconnectSeconds: Optional[int] = Field(default=None, ge=1, le=120)
    recoveryInitialDelayMinutes: Optional[int] = Field(default=None, ge=0, le=1440)
    recoveryFollowupHours: Optional[int] = Field(default=None, ge=1, le=336)
    recoveryMaxFollowups: Optional[int] = Field(default=None, ge=0, le=10)
    recoveryAutoReply: bool = True
    recoveryAutoCallback: bool = True
    recoveryBusinessHoursOnly: bool = True
    recoveryRequireApproval: bool = False
    recoveryMentionSource: bool = True
    targetRegions: list[str] = Field(default_factory=list)
    # Enrol every lead a saved segment matches, alongside any picked by hand.
    segmentId: Optional[str] = None
    launch: bool = False


class CampaignPatch(BaseModel):
    name: Optional[str] = None
    language: Optional[str] = None
    agentName: Optional[str] = None
    objective: Optional[str] = None
    qualifyingQuestions: Optional[list[str]] = None
    startAt: Optional[datetime] = None
    windowStart: Optional[str] = None
    windowEnd: Optional[str] = None
    respectLeadTimezone: Optional[bool] = None
    defaultTimezone: Optional[str] = None
    maxAttempts: Optional[int] = Field(default=None, ge=1, le=10)
    retryIntervalMinutes: Optional[int] = Field(default=None, ge=5, le=10080)
    voicemailEnabled: Optional[bool] = None
    voicemailMessage: Optional[str] = None
    recurrence: Optional[str] = Field(default=None, pattern="^(none|daily|weekly|monthly)$")
    autoEnrollMinFit: Optional[int] = Field(default=None, ge=0, le=100)
    recoveryEnabled: Optional[bool] = None
    recoveryDisconnectSeconds: Optional[int] = Field(default=None, ge=1, le=120)
    recoveryInitialDelayMinutes: Optional[int] = Field(default=None, ge=0, le=1440)
    recoveryFollowupHours: Optional[int] = Field(default=None, ge=1, le=336)
    recoveryMaxFollowups: Optional[int] = Field(default=None, ge=0, le=10)
    recoveryAutoReply: Optional[bool] = None
    recoveryAutoCallback: Optional[bool] = None
    recoveryBusinessHoursOnly: Optional[bool] = None
    recoveryRequireApproval: Optional[bool] = None
    recoveryMentionSource: Optional[bool] = None
    targetRegions: Optional[list[str]] = None


PATCH_MAP = {
    "name": "name", "language": "language", "agentName": "agent_name", "objective": "objective",
    "qualifyingQuestions": "qualifying_questions", "startAt": "start_at", "windowStart": "window_start",
    "windowEnd": "window_end", "respectLeadTimezone": "respect_lead_timezone", "defaultTimezone": "default_timezone",
    "maxAttempts": "max_attempts", "retryIntervalMinutes": "retry_interval_minutes", "voicemailEnabled": "voicemail_enabled",
    "voicemailMessage": "voicemail_message", "recurrence": "recurrence", "autoEnrollMinFit": "auto_enroll_min_fit",
    "recoveryEnabled": "recovery_enabled", "recoveryDisconnectSeconds": "recovery_disconnect_seconds",
    "recoveryInitialDelayMinutes": "recovery_initial_delay_minutes",
    "recoveryFollowupHours": "recovery_followup_hours", "recoveryMaxFollowups": "recovery_max_followups",
    "recoveryAutoReply": "recovery_auto_reply", "recoveryAutoCallback": "recovery_auto_callback",
    "recoveryBusinessHoursOnly": "recovery_business_hours_only",
    "recoveryRequireApproval": "recovery_require_approval",
    "recoveryMentionSource": "recovery_mention_source",
    "targetRegions": "target_regions",
}


def _validate(language: Optional[str], tz: Optional[str]) -> None:
    if language is not None and language not in LANGUAGES:
        raise HTTPException(400, f"Unsupported language. Choose one of: {', '.join(LANGUAGES)}")
    if tz is not None and not valid_tz(tz):
        raise HTTPException(400, f"Unknown time zone '{tz}'")


async def _get(db: AsyncSession, current: CurrentUser, campaign_id: str) -> Campaign:
    c = await db.get(Campaign, campaign_id)
    if not c or c.tenant_id != current.tenant_id:
        raise HTTPException(404, "Campaign not found")
    return c


async def _launch_checks(db: AsyncSession, current: CurrentUser) -> None:
    ensure_calling(current.tenant)
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))).scalar_one_or_none()
    if not profile or not profile.analyzed_at:
        raise HTTPException(409, "Complete business onboarding first so the AI agent knows what it is selling.")
    if profile.validation_status != "approved":
        raise HTTPException(403, f"AI calling is locked until your offering is approved (status: {profile.validation_status}).")
    status = telephony_status(current.tenant)
    if not status["ready"]:
        raise HTTPException(409, status["reason"])


def _aware(dt: Optional[datetime]) -> Optional[datetime]:
    return dt.replace(tzinfo=timezone.utc) if dt and dt.tzinfo is None else dt


@router.get("")
async def list_campaigns(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Campaign).where(Campaign.tenant_id == current.tenant_id)
                             .order_by(Campaign.created_at.desc()))).scalars().all()
    return [campaign_out(c, await campaign_stats(db, c.id)) for c in rows]


@router.post("")
async def create_campaign(body: CampaignIn, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    ensure_calling(current.tenant)
    _validate(body.language, body.defaultTimezone)
    if body.mode == "leads_and_calling" and not current.tenant.lead_gen_enabled:
        raise HTTPException(403, "Leads + Calling needs the Lead Generation product. Enable it under Plans.")
    campaign = Campaign(
        tenant_id=current.tenant_id, name=body.name, mode=body.mode, language=body.language, agent_name=body.agentName,
        objective=body.objective, qualifying_questions=[q for q in body.qualifyingQuestions if q.strip()],
        start_at=_aware(body.startAt), window_start=body.windowStart, window_end=body.windowEnd,
        respect_lead_timezone=body.respectLeadTimezone, default_timezone=body.defaultTimezone,
        max_attempts=body.maxAttempts, retry_interval_minutes=body.retryIntervalMinutes,
        voicemail_enabled=body.voicemailEnabled, voicemail_message=body.voicemailMessage, recurrence=body.recurrence,
        recovery_enabled=body.recoveryEnabled, recovery_disconnect_seconds=body.recoveryDisconnectSeconds,
        recovery_initial_delay_minutes=body.recoveryInitialDelayMinutes,
        recovery_followup_hours=body.recoveryFollowupHours, recovery_max_followups=body.recoveryMaxFollowups,
        recovery_auto_reply=body.recoveryAutoReply, recovery_auto_callback=body.recoveryAutoCallback,
        recovery_business_hours_only=body.recoveryBusinessHoursOnly,
        recovery_require_approval=body.recoveryRequireApproval,
        recovery_mention_source=body.recoveryMentionSource,
        auto_enroll_min_fit=body.autoEnrollMinFit, created_by=current.id,
        target_regions=[r.strip() for r in body.targetRegions if r.strip()],
    )
    db.add(campaign)
    await db.flush()
    lead_ids = list(dict.fromkeys(body.leadIds + await _segment_lead_ids(db, current, body.segmentId)))
    enrolled = await enroll_leads(db, campaign, lead_ids) if lead_ids else {"added": 0, "skipped": []}
    if body.launch:
        await _launch_checks(db, current)
        await launch(db, campaign)
    audit(db, "campaign.created", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="campaign", target_id=campaign.id, detail={"mode": body.mode, "leads": enrolled["added"],
                                                                 "launched": body.launch}, ip=client_ip(request))
    await db.commit()
    return {**campaign_out(campaign, await campaign_stats(db, campaign.id)), "enrollment": enrolled}


@router.get("/{campaign_id}")
async def get_campaign(campaign_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    c = await _get(db, current, campaign_id)
    rows = (await db.execute(select(CampaignLead, Lead).join(Lead, Lead.id == CampaignLead.lead_id)
                             .where(CampaignLead.campaign_id == c.id).order_by(Lead.fit_total.desc()))).all()
    calls = (await db.execute(select(Call).where(Call.campaign_id == c.id).order_by(Call.created_at.desc()).limit(50))).scalars().all()
    return {
        **campaign_out(c, await campaign_stats(db, c.id)),
        "enrollments": [campaign_lead_out(cl, lead) for cl, lead in rows],
        "calls": [call_out(call, include_transcript=False) for call in calls],
        "telephony": telephony_status(current.tenant),
    }


@router.patch("/{campaign_id}")
async def update_campaign(campaign_id: str, body: CampaignPatch, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    c = await _get(db, current, campaign_id)
    _validate(body.language, body.defaultTimezone)
    for field, column in PATCH_MAP.items():
        value = getattr(body, field)
        if value is not None:
            setattr(c, column, _aware(value) if isinstance(value, datetime) else value)
    await db.commit()
    return campaign_out(c, await campaign_stats(db, c.id))


class LeadIds(BaseModel):
    leadIds: list[str] = Field(default_factory=list)
    segmentId: Optional[str] = None


async def _segment_lead_ids(db: AsyncSession, current: CurrentUser, segment_id: Optional[str]) -> list[str]:
    """Every lead a saved segment currently matches — the segment's filters are the
    campaign's targeting criteria, evaluated now rather than copied as a fixed list."""
    if not segment_id:
        return []
    segment = await db.get(LeadSegment, segment_id)
    if not segment or segment.tenant_id != current.tenant_id:
        raise HTTPException(404, "Segment not found")
    f = LeadFilters(**(segment.filters or {}))
    query = _apply_filters(select(Lead.id), current.tenant_id, f.q, f.status, f.origin, f.minFit, f.source, f.hot,
                           f.hasPhone, f.runId, f.oppType, f.location or None, f.industry or None,
                           f.withinDays or None)
    return list((await db.execute(query)).scalars().all())


@router.post("/{campaign_id}/leads")
async def add_leads(campaign_id: str, body: LeadIds, current: CurrentUser = Depends(get_current_user),
                    db: AsyncSession = Depends(get_db)):
    ensure_calling(current.tenant)
    c = await _get(db, current, campaign_id)
    lead_ids = list(dict.fromkeys(body.leadIds + await _segment_lead_ids(db, current, body.segmentId)))
    if not lead_ids:
        raise HTTPException(400, "Choose leads or a saved segment.")
    result = await enroll_leads(db, c, lead_ids)
    await db.commit()
    return result


@router.delete("/{campaign_id}/leads/{lead_id}", status_code=204)
async def remove_lead(campaign_id: str, lead_id: str, current: CurrentUser = Depends(get_current_user),
                      db: AsyncSession = Depends(get_db)):
    c = await _get(db, current, campaign_id)
    cl = (await db.execute(select(CampaignLead).where(CampaignLead.campaign_id == c.id,
                                                      CampaignLead.lead_id == lead_id))).scalar_one_or_none()
    if cl:
        await db.delete(cl)
        await db.commit()


async def _set_status(db: AsyncSession, current: CurrentUser, campaign_id: str, action: str, request: Request) -> dict:
    c = await _get(db, current, campaign_id)
    if action in ("launch", "resume"):
        await _launch_checks(db, current)
        if action == "resume" and c.status != "paused":
            raise HTTPException(409, "Only paused campaigns can be resumed.")
        await launch(db, c)
    elif action == "pause":
        if c.status not in ("running", "scheduled"):
            raise HTTPException(409, "Campaign is not running.")
        c.status = "paused"
    elif action == "repeat":
        await _launch_checks(db, current)
        c.status, c.next_run_at = "scheduled", datetime.now(timezone.utc)
    audit(db, f"campaign.{action}", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="campaign", target_id=c.id, ip=client_ip(request))
    await db.commit()
    return campaign_out(c, await campaign_stats(db, c.id))


@router.post("/{campaign_id}/launch")
async def launch_campaign(campaign_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    return await _set_status(db, current, campaign_id, "launch", request)


@router.post("/{campaign_id}/pause")
async def pause_campaign(campaign_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    return await _set_status(db, current, campaign_id, "pause", request)


@router.post("/{campaign_id}/resume")
async def resume_campaign(campaign_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    return await _set_status(db, current, campaign_id, "resume", request)


@router.post("/{campaign_id}/repeat")
async def repeat_campaign(campaign_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Manually re-run now: retry only prospects who have not responded."""
    return await _set_status(db, current, campaign_id, "repeat", request)


@router.delete("/{campaign_id}", status_code=204)
async def delete_campaign(campaign_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    c = await _get(db, current, campaign_id)
    if c.status == "running":
        raise HTTPException(409, "Pause the campaign before deleting it.")
    await db.delete(c)
    audit(db, "campaign.deleted", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="campaign", target_id=campaign_id, ip=client_ip(request))
    await db.commit()
