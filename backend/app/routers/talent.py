"""
Talent marketplace — the two-sided half of the product.

An individual publishes an open-to-work profile. A company searches for people,
and the AI ranks them against the role. The company then talks to that person's
AI agent (never to scraped contact details), and if it goes well either side
proposes a real meeting with a join link.
"""

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, notify, record_usage
from app.core.entitlements import ensure_active
from app.core.security import CurrentUser, get_current_user
from app.core.serializers import agent_session_out, match_out, meeting_out, talent_card_out, talent_out
from app.db import get_db
from app.models.db_models import AgentSession, BusinessProfile, Match, Meeting, TalentProfile, Tenant, User, utcnow
from app.services.gemini_service import gemini_service
from app.services.languages import LANGUAGES
from app.services.persona import is_individual
from app.services.talent import (
    MAX_AGENT_TURNS,
    agent_turn,
    rank_candidates,
    seed_from_business,
    summarize_session,
    weighted_fit,
)
from app.services.timezones import valid_tz

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/talent", tags=["Talent"])
matches_router = APIRouter(prefix="/matches", tags=["Matches"])
meetings_router = APIRouter(prefix="/meetings", tags=["Meetings"])

AVAILABILITY = {"available", "open", "unavailable"}
ENGAGEMENT = {"full_time", "part_time", "contract", "freelance"}


# ───────────────────────── helpers ─────────────────────────


def _require_individual(current: CurrentUser) -> None:
    if not is_individual(current.tenant.account_type):
        raise HTTPException(403, "This is for individual accounts. Companies search for people under Talent.")


def _require_company(current: CurrentUser) -> None:
    if is_individual(current.tenant.account_type):
        raise HTTPException(403, "This is for company accounts.")


async def _profile(db: AsyncSession, tenant_id: str) -> TalentProfile:
    row = (await db.execute(select(TalentProfile).where(TalentProfile.tenant_id == tenant_id))).scalar_one_or_none()
    if row:
        return row
    business = (
        await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id))
    ).scalar_one_or_none()
    row = TalentProfile(tenant_id=tenant_id)
    seed_from_business(row, business)
    db.add(row)
    await db.flush()
    return row


async def _owner_name(db: AsyncSession, tenant_id: str) -> str:
    """The person's own name — what their agent introduces itself with."""
    user = (
        await db.execute(select(User).where(User.tenant_id == tenant_id).order_by(User.created_at))
    ).scalars().first()
    if user:
        return user.name
    tenant = await db.get(Tenant, tenant_id)
    return tenant.name if tenant else "the candidate"


async def _tenant_name(db: AsyncSession, tenant_id: str) -> str:
    tenant = await db.get(Tenant, tenant_id)
    return tenant.name if tenant else ""


async def _get_match(db: AsyncSession, current: CurrentUser, match_id: str) -> Match:
    match = await db.get(Match, match_id)
    if not match or current.tenant_id not in (match.company_tenant_id, match.talent_tenant_id):
        raise HTTPException(404, "Match not found")
    return match


def _side(current: CurrentUser, match: Match) -> str:
    return "company" if current.tenant_id == match.company_tenant_id else "talent"


async def _match_payload(db: AsyncSession, match: Match, *, detail: bool = False) -> dict[str, Any]:
    talent = (
        await db.execute(select(TalentProfile).where(TalentProfile.tenant_id == match.talent_tenant_id))
    ).scalar_one_or_none()
    meetings = (
        await db.execute(select(Meeting).where(Meeting.match_id == match.id).order_by(Meeting.start_at))
    ).scalars().all()
    sessions = (
        await db.execute(select(AgentSession).where(AgentSession.match_id == match.id).order_by(AgentSession.started_at))
    ).scalars().all()
    return match_out(
        match,
        talent_name=await _owner_name(db, match.talent_tenant_id),
        company_name=await _tenant_name(db, match.company_tenant_id),
        talent=talent if detail else None,
        meetings=list(meetings),
        sessions=list(sessions),
    )


# ───────────────────────── the individual's own profile ─────────────────────────


class TalentUpdate(BaseModel):
    headline: Optional[str] = Field(default=None, max_length=200)
    summary: Optional[str] = None
    skills: Optional[list[str]] = None
    roleTitles: Optional[list[str]] = None
    yearsExperience: Optional[int] = Field(default=None, ge=0, le=70)
    seniority: Optional[str] = None
    engagement: Optional[list[str]] = None
    availability: Optional[str] = None
    hoursPerWeek: Optional[int] = Field(default=None, ge=0, le=80)
    noticePeriod: Optional[str] = Field(default=None, max_length=60)
    rateExpectation: Optional[str] = Field(default=None, max_length=120)
    locations: Optional[list[str]] = None
    remoteOk: Optional[bool] = None
    languages: Optional[list[str]] = None
    timezone: Optional[str] = None
    portfolioUrl: Optional[str] = Field(default=None, max_length=500)
    agentName: Optional[str] = Field(default=None, max_length=60)
    published: Optional[bool] = None


@router.get("/me")
async def my_talent_profile(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    _require_individual(current)
    profile = await _profile(db, current.tenant_id)
    await db.commit()
    return talent_out(profile)


@router.put("/me")
async def update_talent_profile(
    body: TalentUpdate,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_individual(current)
    ensure_active(current.tenant)
    profile = await _profile(db, current.tenant_id)

    if body.availability is not None and body.availability not in AVAILABILITY:
        raise HTTPException(400, "Availability must be available, open or unavailable.")
    if body.engagement is not None and any(e not in ENGAGEMENT for e in body.engagement):
        raise HTTPException(400, "Engagement must be full_time, part_time, contract or freelance.")
    if body.timezone is not None and not valid_tz(body.timezone):
        raise HTTPException(400, "Unknown time zone.")

    simple = {
        "headline": body.headline, "summary": body.summary, "seniority": body.seniority,
        "availability": body.availability, "notice_period": body.noticePeriod,
        "rate_expectation": body.rateExpectation, "portfolio_url": body.portfolioUrl,
        "timezone": body.timezone, "agent_name": body.agentName,
    }
    for field, value in simple.items():
        if value is not None:
            setattr(profile, field, value.strip() if isinstance(value, str) else value)
    lists = {"skills": body.skills, "role_titles": body.roleTitles, "engagement": body.engagement,
             "locations": body.locations, "languages": body.languages}
    for field, value in lists.items():
        if value is not None:
            setattr(profile, field, [v.strip() for v in value if v and v.strip()][:25])
    for field, value in {"years_experience": body.yearsExperience, "hours_per_week": body.hoursPerWeek}.items():
        if value is not None:
            setattr(profile, field, value)
    if body.remoteOk is not None:
        profile.remote_ok = body.remoteOk

    if body.published is not None and body.published != profile.published:
        if body.published and not (profile.headline and profile.skills):
            raise HTTPException(400, "Add a headline and at least one skill before going visible to companies.")
        profile.published = body.published
        profile.published_at = utcnow() if body.published else None
        audit(db, "talent.published" if body.published else "talent.unpublished", tenant_id=current.tenant_id,
              actor_user_id=current.id, actor_email=current.user.email, target_type="talent", target_id=profile.id)
    await db.commit()
    return talent_out(profile)


# ───────────────────────── company side: find people ─────────────────────────


class TalentSearch(BaseModel):
    roleTitle: str = Field(default="", max_length=200)
    roleDescription: str = ""
    skills: list[str] = Field(default_factory=list)
    availability: Optional[str] = None
    engagement: Optional[str] = None
    remoteOnly: bool = False
    minYears: int = 0
    rank: bool = True


@router.post("/search")
async def search_talent(
    body: TalentSearch, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """Published people who match the filters, ranked against the role by the AI."""
    _require_company(current)
    ensure_active(current.tenant)

    stmt = select(TalentProfile).where(TalentProfile.published.is_(True))
    if body.availability in AVAILABILITY:
        stmt = stmt.where(TalentProfile.availability == body.availability)
    else:
        stmt = stmt.where(TalentProfile.availability != "unavailable")
    if body.minYears:
        stmt = stmt.where(TalentProfile.years_experience >= body.minYears)
    if body.remoteOnly:
        stmt = stmt.where(TalentProfile.remote_ok.is_(True))
    rows = list((await db.execute(stmt.order_by(TalentProfile.published_at.desc()).limit(60))).scalars().all())

    terms = [s.lower().strip() for s in body.skills if s.strip()]
    if not terms and body.roleTitle:
        terms = [w for w in body.roleTitle.lower().split() if len(w) > 2]
    if terms:
        def hits(t: TalentProfile) -> int:
            haystack = " ".join([t.headline or "", t.summary or "", " ".join(t.skills or []),
                                 " ".join(t.role_titles or [])]).lower()
            return sum(1 for term in terms if term in haystack)
        rows = [t for t in rows if hits(t)] or rows
        rows.sort(key=hits, reverse=True)
    if body.engagement in ENGAGEMENT:
        rows = [t for t in rows if body.engagement in (t.engagement or [])] or rows

    scores: dict[str, dict[str, Any]] = {}
    if body.rank and body.roleTitle and gemini_service.is_configured():
        business = (
            await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))
        ).scalar_one_or_none()
        scores = await rank_candidates(
            body.roleTitle, body.roleDescription, current.tenant.name,
            business.description if business else "", rows,
        )
        if scores:
            record_usage(db, current.tenant_id, "ai_request", 1)
            await db.commit()

    cards = [talent_card_out(t, await _owner_name(db, t.tenant_id), scores.get(t.id)) for t in rows[:30]]
    cards.sort(key=lambda c: (c["fit"] or {}).get("total", -1), reverse=True)
    # The pool size tells a company whether "no results" means an empty market or
    # filters that are too narrow.
    pool = (await db.execute(
        select(func.count(TalentProfile.id)).where(TalentProfile.published.is_(True),
                                                   TalentProfile.availability != "unavailable")
    )).scalar_one()
    return {"items": cards, "total": len(cards), "ranked": bool(scores), "poolSize": int(pool)}


class MatchCreate(BaseModel):
    talentTenantId: str
    roleTitle: str = Field(min_length=2, max_length=200)
    roleDescription: str = ""


@matches_router.post("")
async def create_match(
    body: MatchCreate,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """A company opens a conversation about one person for one role."""
    _require_company(current)
    ensure_active(current.tenant)
    profile = (
        await db.execute(select(TalentProfile).where(TalentProfile.tenant_id == body.talentTenantId))
    ).scalar_one_or_none()
    if not profile or not profile.published:
        raise HTTPException(404, "That person is not open to work right now.")

    existing = (
        await db.execute(
            select(Match).where(
                Match.company_tenant_id == current.tenant_id,
                Match.talent_tenant_id == body.talentTenantId,
                Match.role_title == body.roleTitle.strip(),
            )
        )
    ).scalar_one_or_none()
    if existing:
        return await _match_payload(db, existing, detail=True)

    business = (
        await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == current.tenant_id))
    ).scalar_one_or_none()
    scores = await rank_candidates(body.roleTitle, body.roleDescription, current.tenant.name,
                                   business.description if business else "", [profile])
    fit = scores.get(profile.id) or {}
    match = Match(
        company_tenant_id=current.tenant_id,
        talent_tenant_id=body.talentTenantId,
        created_by="company",
        role_title=body.roleTitle.strip(),
        role_description=body.roleDescription.strip(),
        fit_skills=fit.get("skills", 0),
        fit_experience=fit.get("experience", 0),
        fit_availability=fit.get("availability", 0),
        fit_total=fit.get("total", weighted_fit(0, 0, 0)),
        fit_reasoning=fit.get("reasoning", ""),
        evidence=fit.get("evidence", []),
        gaps=fit.get("gaps", []),
    )
    db.add(match)
    await db.flush()
    notify(db, body.talentTenantId, "talent.match", f"{current.tenant.name} is interested in you",
           f"Role: {match.role_title}. Their team can talk to your AI agent first.", f"/matches/{match.id}")
    audit(db, "talent.match_created", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="match", target_id=match.id,
          detail={"role": match.role_title})
    await db.commit()
    return await _match_payload(db, match, detail=True)


@matches_router.get("")
async def list_matches(
    status: Optional[str] = None,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Both sides see the same matches, from their own side."""
    stmt = select(Match).where(
        or_(Match.company_tenant_id == current.tenant_id, Match.talent_tenant_id == current.tenant_id)
    )
    if status:
        stmt = stmt.where(Match.status.in_(status.split(",")))
    rows = (await db.execute(stmt.order_by(Match.updated_at.desc()).limit(200))).scalars().all()
    return {"items": [await _match_payload(db, m) for m in rows], "side": "individual" if is_individual(current.tenant.account_type) else "company"}


@matches_router.get("/{match_id}")
async def get_match(match_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    match = await _get_match(db, current, match_id)
    return await _match_payload(db, match, detail=True)


# ───────────────────────── company talks to the person's agent ─────────────────────────


def _append(session: AgentSession, speaker: str, text: str) -> None:
    session.transcript = [*(session.transcript or []), {"speaker": speaker, "text": text, "at": utcnow().isoformat()}]
    session.turn_count = len(session.transcript)


class SessionStart(BaseModel):
    language: str = "en"


@matches_router.post("/{match_id}/sessions")
async def start_agent_session(
    match_id: str,
    body: SessionStart,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    match = await _get_match(db, current, match_id)
    if _side(current, match) != "company":
        raise HTTPException(403, "Only the company side talks to the agent.")
    ensure_active(current.tenant)
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured.")
    if body.language not in LANGUAGES:
        raise HTTPException(400, "Unsupported language")

    profile = (
        await db.execute(select(TalentProfile).where(TalentProfile.tenant_id == match.talent_tenant_id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(404, "That person no longer has a profile.")

    session = AgentSession(
        match_id=match.id, company_tenant_id=match.company_tenant_id, talent_tenant_id=match.talent_tenant_id,
        started_by_user_id=current.id, language=body.language,
    )
    db.add(session)
    talent_name = await _owner_name(db, match.talent_tenant_id)
    turn = await agent_turn(profile, talent_name, profile.agent_name, current.tenant.name, match.role_title,
                            match.role_description, [], body.language, "opening")
    _append(session, "agent", turn["reply"])
    record_usage(db, current.tenant_id, "ai_request", 1)
    await db.commit()
    return {"session": agent_session_out(session), "reply": turn["reply"], "intent": turn["intent"], "ended": False}


class SessionTurn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


@matches_router.post("/{match_id}/sessions/{session_id}/turn")
async def agent_session_turn(
    match_id: str,
    session_id: str,
    body: SessionTurn,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    match = await _get_match(db, current, match_id)
    if _side(current, match) != "company":
        raise HTTPException(403, "Only the company side talks to the agent.")
    session = await db.get(AgentSession, session_id)
    if not session or session.match_id != match.id:
        raise HTTPException(404, "Conversation not found")
    if session.status != "in_progress":
        raise HTTPException(409, "This conversation has ended.")

    profile = (
        await db.execute(select(TalentProfile).where(TalentProfile.tenant_id == match.talent_tenant_id))
    ).scalar_one_or_none()
    if not profile:
        raise HTTPException(404, "That person no longer has a profile.")

    _append(session, "company", body.text.strip())
    talent_name = await _owner_name(db, match.talent_tenant_id)
    mode = "wrap_up" if session.turn_count >= MAX_AGENT_TURNS else "reply"
    turn = await agent_turn(profile, talent_name, profile.agent_name, current.tenant.name, match.role_title,
                            match.role_description, session.transcript, session.language, mode)
    _append(session, "agent", turn["reply"])
    record_usage(db, current.tenant_id, "ai_request", 1)
    ended = turn["intent"] != "continue"
    if ended:
        session.outcome = turn["intent"]
    await db.commit()
    return {"reply": turn["reply"], "intent": turn["intent"], "isObjection": turn["is_objection"], "ended": ended}


@matches_router.post("/{match_id}/sessions/{session_id}/end")
async def end_agent_session(
    match_id: str, session_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    match = await _get_match(db, current, match_id)
    if _side(current, match) != "company":
        raise HTTPException(403, "Only the company side talks to the agent.")
    session = await db.get(AgentSession, session_id)
    if not session or session.match_id != match.id:
        raise HTTPException(404, "Conversation not found")

    if session.status == "in_progress":
        session.status = "completed"
        session.ended_at = utcnow()
        session.duration_seconds = int((session.ended_at - session.started_at).total_seconds())

    talent_name = await _owner_name(db, match.talent_tenant_id)
    result = await summarize_session(current.tenant.name, talent_name, match.role_title, session.transcript or [])
    if result:
        session.summary = result.get("summary", "")
        session.questions_asked = result.get("questions_asked", [])
        session.open_points = result.get("open_points", [])
        session.next_step = result.get("next_step", "")
        match.company_interest = result.get("company_interest")
        record_usage(db, current.tenant_id, "ai_request", 1)
    if match.status == "new":
        match.status = "agent_talked"
    match.updated_at = utcnow()

    notify(db, match.talent_tenant_id, "talent.session",
           f"{current.tenant.name} spoke with your agent",
           (session.summary or "Open the match to read the full conversation.")[:300], f"/matches/{match.id}")
    audit(db, "talent.agent_session", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="match", target_id=match.id,
          detail={"turns": session.turn_count, "interest": match.company_interest})
    await db.commit()
    return agent_session_out(session)


@matches_router.get("/{match_id}/sessions/{session_id}")
async def get_agent_session(
    match_id: str, session_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """Either side can read the full transcript — the person sees what was said on their behalf."""
    match = await _get_match(db, current, match_id)
    session = await db.get(AgentSession, session_id)
    if not session or session.match_id != match.id:
        raise HTTPException(404, "Conversation not found")
    return agent_session_out(session)


# ───────────────────────── meetings ─────────────────────────


class MeetingCreate(BaseModel):
    startAt: datetime
    durationMinutes: int = Field(default=30, ge=15, le=180)
    title: str = Field(default="", max_length=200)
    agenda: str = ""
    timezone: str = "UTC"


@matches_router.post("/{match_id}/meetings")
async def propose_meeting(
    match_id: str,
    body: MeetingCreate,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Either side proposes a real meeting; the other side confirms."""
    match = await _get_match(db, current, match_id)
    ensure_active(current.tenant)
    start = body.startAt if body.startAt.tzinfo else body.startAt.replace(tzinfo=timezone.utc)
    if start < utcnow() - timedelta(minutes=5):
        raise HTTPException(400, "Choose a time in the future.")
    if not valid_tz(body.timezone):
        raise HTTPException(400, "Unknown time zone.")

    side = _side(current, match)
    talent_name = await _owner_name(db, match.talent_tenant_id)
    company_name = await _tenant_name(db, match.company_tenant_id)
    meeting = Meeting(
        match_id=match.id,
        company_tenant_id=match.company_tenant_id,
        talent_tenant_id=match.talent_tenant_id,
        proposed_by=side,
        title=body.title.strip() or f"{match.role_title or 'Intro call'} — {company_name} & {talent_name}",
        agenda=body.agenda.strip(),
        start_at=start,
        duration_minutes=body.durationMinutes,
        timezone=body.timezone,
        join_url=f"https://meet.jit.si/asa-{match.id}-{secrets.token_urlsafe(6)}",
    )
    db.add(meeting)
    match.status = "meeting_proposed"
    match.updated_at = utcnow()
    other = match.talent_tenant_id if side == "company" else match.company_tenant_id
    proposer = company_name if side == "company" else talent_name
    notify(db, other, "meeting.proposed", f"{proposer} proposed a meeting",
           f"{meeting.title} — {start.strftime('%a %d %b %H:%M')} UTC. Confirm or decline.", f"/matches/{match.id}")
    audit(db, "meeting.proposed", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="meeting", target_id=meeting.id)
    await db.commit()
    return meeting_out(meeting)


class MeetingDecision(BaseModel):
    accept: bool


@meetings_router.post("/{meeting_id}/decision")
async def decide_meeting(
    meeting_id: str,
    body: MeetingDecision,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    meeting = await db.get(Meeting, meeting_id)
    if not meeting or current.tenant_id not in (meeting.company_tenant_id, meeting.talent_tenant_id):
        raise HTTPException(404, "Meeting not found")
    if meeting.status != "proposed":
        raise HTTPException(409, f"This meeting is already {meeting.status}.")
    match = await db.get(Match, meeting.match_id)
    side = "company" if current.tenant_id == meeting.company_tenant_id else "talent"
    if side == meeting.proposed_by:
        raise HTTPException(403, "The other side confirms the meeting you proposed.")

    meeting.status = "confirmed" if body.accept else "declined"
    meeting.decided_at = utcnow()
    if match:
        match.status = "meeting_confirmed" if body.accept else "agent_talked"
        match.updated_at = utcnow()
    other = meeting.talent_tenant_id if side == "company" else meeting.company_tenant_id
    who = await _tenant_name(db, current.tenant_id) if side == "company" else await _owner_name(db, current.tenant_id)
    notify(db, other, "meeting.confirmed" if body.accept else "meeting.declined",
           f"{who} {'confirmed' if body.accept else 'declined'} the meeting", meeting.title,
           f"/matches/{meeting.match_id}")
    audit(db, "meeting.confirmed" if body.accept else "meeting.declined", tenant_id=current.tenant_id,
          actor_user_id=current.id, actor_email=current.user.email, target_type="meeting", target_id=meeting.id)
    await db.commit()
    return meeting_out(meeting)


@meetings_router.get("")
async def list_meetings(
    upcoming: bool = Query(default=False),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Meeting).where(
        or_(Meeting.company_tenant_id == current.tenant_id, Meeting.talent_tenant_id == current.tenant_id)
    )
    if upcoming:
        stmt = stmt.where(Meeting.start_at >= utcnow() - timedelta(hours=1), Meeting.status.in_(("proposed", "confirmed")))
    rows = (await db.execute(stmt.order_by(Meeting.start_at).limit(100))).scalars().all()
    out = []
    for m in rows:
        match = await db.get(Match, m.match_id)
        out.append({
            **meeting_out(m),
            "side": "company" if current.tenant_id == m.company_tenant_id else "talent",
            "withName": await _owner_name(db, m.talent_tenant_id) if current.tenant_id == m.company_tenant_id
            else await _tenant_name(db, m.company_tenant_id),
            "roleTitle": match.role_title if match else "",
        })
    return {"items": out}
