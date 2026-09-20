"""
Calls router — call history, transcripts & AI insights, recordings, re-analysis,
and one-off "call this lead now" dialing.
"""

from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit
from app.core.entitlements import ensure_calling, remaining_voice_seconds
from app.core.fraud import check_call_velocity
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import call_out
from app.db import get_db
from app.models.db_models import BusinessProfile, Call, DoNotCall, Lead
from app.services.call_analysis import analyze_call
from app.services.campaign_engine import create_and_dial
from app.services.languages import LANGUAGES, list_languages
from app.services.phones import phone_digits
from app.services.telephony import NOT_ALLOWED, TelephonyError, credentials, number_allowed, telephony_status

router = APIRouter(prefix="/calls", tags=["Calls"])


async def _get(db: AsyncSession, current: CurrentUser, call_id: str) -> Call:
    call = await db.get(Call, call_id)
    if not call or call.tenant_id != current.tenant_id:
        raise HTTPException(404, "Call not found")
    return call


@router.get("/languages")
async def languages(current: CurrentUser = Depends(get_current_user)):
    return list_languages()


@router.get("")
async def list_calls(
    campaignId: Optional[str] = None,
    leadId: Optional[str] = None,
    status: Optional[str] = None,
    interest: Optional[str] = None,
    page: int = Query(1, ge=1),
    pageSize: int = Query(50, ge=1, le=200),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conds = [Call.tenant_id == current.tenant_id]
    if campaignId:
        conds.append(Call.campaign_id == campaignId)
    if leadId:
        conds.append(Call.lead_id == leadId)
    if status:
        conds.append(Call.status.in_(status.split(",")))
    if interest:
        conds.append(Call.interest_level.in_(interest.split(",")))
    total = (await db.execute(select(func.count(Call.id)).where(*conds))).scalar_one()
    rows = (await db.execute(select(Call, Lead).outerjoin(Lead, Lead.id == Call.lead_id).where(*conds)
                             .order_by(Call.created_at.desc()).offset((page - 1) * pageSize).limit(pageSize))).all()
    return {"items": [call_out(c, lead, include_transcript=False) for c, lead in rows], "total": total}


@router.get("/{call_id}")
async def get_call(call_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    call = await _get(db, current, call_id)
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    return {**call_out(call, lead), "followUpEmail": call.follow_up_email, "agentOutcome": call.agent_outcome,
            "hasRecording": bool(call.recording_url)}


@router.get("/{call_id}/recording")
async def recording(call_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    call = await _get(db, current, call_id)
    if not call.recording_url:
        raise HTTPException(404, "No recording for this call")
    try:
        sid, token, _ = credentials(current.tenant)
    except TelephonyError as e:
        raise HTTPException(409, str(e))
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.get(f"{call.recording_url}.mp3", auth=(sid, token))
    if resp.status_code != 200:
        raise HTTPException(502, "Could not fetch the recording from the telephony provider.")
    return Response(content=resp.content, media_type="audio/mpeg")


@router.post("/{call_id}/analyze")
async def reanalyze(call_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    call = await _get(db, current, call_id)
    call.analyzed = False
    await analyze_call(db, call)
    await db.commit()
    return call_out(call)


class DialRequest(BaseModel):
    leadId: str
    language: str = "en"


@router.post("/{call_id}/cancel-retry")
async def cancel_retry(call_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    """Stop the automatic retry scheduled after an unanswered call.

    Retrying is the default because a prospect who missed one call has not said no.
    Someone who decides otherwise must be able to stop it before it dials again.
    """
    call = await _get(db, current, call_id)
    if not call.next_retry_at:
        raise HTTPException(409, "There is no retry scheduled for this call.")
    call.next_retry_at, call.retry_cancelled = None, True
    audit(db, "call.retry_cancelled", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="call", target_id=call.id, ip=client_ip(request))
    await db.commit()
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    return call_out(call, lead)


@router.post("/dial")
async def dial(body: DialRequest, request: Request, current: CurrentUser = Depends(get_current_user),
               db: AsyncSession = Depends(get_db)):
    """Call one lead right now with the AI agent (outside any campaign)."""
    ensure_calling(current.tenant)
    if body.language not in LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))).scalar_one_or_none()
    if not profile or profile.validation_status != "approved":
        raise HTTPException(403, "AI calling is locked until your offering is approved.")
    status = telephony_status(current.tenant)
    if not status["ready"]:
        raise HTTPException(409, status["reason"])
    lead = await db.get(Lead, body.leadId)
    if not lead or lead.tenant_id != current.tenant_id:
        raise HTTPException(404, "Lead not found")
    if not lead.phone:
        raise HTTPException(400, "This lead has no phone number.")
    if not number_allowed(current.tenant, lead.phone):
        raise HTTPException(403, NOT_ALLOWED)
    dnc = (await db.execute(select(DoNotCall.phone).where(DoNotCall.tenant_id == current.tenant_id))).scalars().all()
    if lead.status == "do_not_call" or phone_digits(lead.phone) in {phone_digits(p) for p in dnc}:
        raise HTTPException(403, "This number is on your Do-Not-Call list.")
    if await remaining_voice_seconds(db, current.tenant) <= 0:
        raise HTTPException(402, "Monthly voice minutes are used up.")
    if not await check_call_velocity(db, current.tenant_id):
        await db.commit()
        raise HTTPException(429, "Call volume limit reached. Try again later.")
    try:
        call = await create_and_dial(db, current.tenant, lead, None, None, body.language)
    except TelephonyError as e:
        await db.commit()
        raise HTTPException(502, str(e))
    audit(db, "call.dial_now", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="call", target_id=call.id, ip=client_ip(request))
    await db.commit()
    return call_out(call, lead)
