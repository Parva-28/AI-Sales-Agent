"""
Analytics router — funnel, source performance, call outcomes, usage and trends,
all computed live from the tenant's data.
"""

from collections import Counter, defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import usage_by_kind_this_month
from app.core.entitlements import calling_blocker
from app.core.security import CurrentUser, get_current_user
from app.core.serializers import lead_out
from app.db import get_db
from app.models.db_models import Call, Campaign, Lead, utcnow

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
async def overview(days: int = Query(30, ge=1, le=365), current: CurrentUser = Depends(get_current_user),
                   db: AsyncSession = Depends(get_db)):
    tid = current.tenant_id
    since = utcnow() - timedelta(days=days)

    leads = (await db.execute(select(Lead.id, Lead.origin, Lead.source_platform, Lead.fit_total, Lead.status,
                                     Lead.is_hot, Lead.phone, Lead.created_at).where(Lead.tenant_id == tid))).all()
    calls = (await db.execute(select(Call.lead_id, Call.status, Call.interest_level, Call.duration_seconds, Call.channel,
                                     Call.created_at, Call.sentiment).where(Call.tenant_id == tid, Call.created_at >= since))).all()

    period_leads = [l for l in leads if l.created_at >= since]
    conversations = [c for c in calls if c.status == "completed" and c.interest_level]
    contacted_leads = {c.lead_id for c in calls if c.lead_id}
    conversed_leads = {c.lead_id for c in conversations if c.lead_id}

    funnel = [
        {"stage": "Discovered / imported", "value": len(period_leads)},
        {"stage": "Qualified (fit ≥ 70)", "value": sum(1 for l in period_leads if l.fit_total >= 70 or l.origin == "imported")},
        {"stage": "Contactable (phone)", "value": sum(1 for l in period_leads if l.phone)},
        {"stage": "Called", "value": len(contacted_leads)},
        {"stage": "Conversations", "value": len(conversed_leads)},
        {"stage": "Interested", "value": sum(1 for l in leads if l.status == "interested")},
    ]

    by_source: dict[str, dict] = defaultdict(lambda: {"leads": 0, "fitSum": 0, "hot": 0, "interested": 0})
    for l in period_leads:
        s = by_source[l.source_platform or "Unknown"]
        s["leads"] += 1
        s["fitSum"] += l.fit_total
        s["hot"] += 1 if l.is_hot else 0
        s["interested"] += 1 if l.status == "interested" else 0
    sources = sorted(
        ({"source": k, "leads": v["leads"], "avgFit": round(v["fitSum"] / v["leads"]) if v["leads"] else 0,
          "hot": v["hot"], "interested": v["interested"]} for k, v in by_source.items()),
        key=lambda x: x["leads"], reverse=True)

    buckets = Counter()
    for l in period_leads:
        if l.origin == "imported":
            continue
        b = min(l.fit_total // 10 * 10, 90)
        buckets[f"{b}-{b + 9}"] += 1
    fit_distribution = [{"range": f"{b}-{b + 9}", "count": buckets.get(f"{b}-{b + 9}", 0)} for b in range(0, 100, 10)]

    series: dict[str, dict] = {}
    for i in range(days - 1, -1, -1):
        day = (utcnow() - timedelta(days=i)).date().isoformat()
        series[day] = {"date": day, "leads": 0, "calls": 0, "interested": 0}
    for l in period_leads:
        d = l.created_at.date().isoformat()
        if d in series:
            series[d]["leads"] += 1
    for c in calls:
        d = c.created_at.date().isoformat()
        if d in series:
            series[d]["calls"] += 1
            series[d]["interested"] += 1 if c.interest_level == "hot" else 0

    phone_calls = [c for c in calls if c.channel == "phone"]
    hot = (await db.execute(select(Lead).where(Lead.tenant_id == tid, Lead.status == "interested")
                            .order_by(Lead.interest_score.desc(), Lead.updated_at.desc()).limit(10))).scalars().all()
    campaigns = (await db.execute(select(Campaign.status, func.count(Campaign.id)).where(Campaign.tenant_id == tid)
                                  .group_by(Campaign.status))).all()

    month = await usage_by_kind_this_month(db, tid, ("voice_seconds", "lead_created"))
    voice_used, leads_used = month["voice_seconds"], month["lead_created"]
    return {
        "periodDays": days,
        "kpis": {
            "leads": len(period_leads),
            "highIntent": sum(1 for l in period_leads if l.fit_total >= 80),
            "calls": len(calls),
            "phoneCalls": len(phone_calls),
            "conversations": len(conversations),
            "interested": sum(1 for l in leads if l.status == "interested"),
            "callbacks": sum(1 for l in leads if l.status == "callback"),
            "connectRate": round(100 * sum(1 for c in phone_calls if c.status == "completed") / len(phone_calls)) if phone_calls else 0,
            "avgCallSeconds": round(sum(c.duration_seconds for c in conversations) / len(conversations)) if conversations else 0,
            "avgFit": round(sum(l.fit_total for l in period_leads if l.origin != "imported") /
                            max(1, sum(1 for l in period_leads if l.origin != "imported"))),
        },
        "funnel": funnel,
        "sources": sources,
        "fitDistribution": fit_distribution,
        "callOutcomes": dict(Counter(c.status for c in calls)),
        "interestLevels": dict(Counter(c.interest_level for c in conversations)),
        "sentiment": dict(Counter(c.sentiment for c in conversations if c.sentiment)),
        "series": list(series.values()),
        "campaigns": {s: n for s, n in campaigns},
        "hotProspects": [lead_out(l) for l in hot],
        "usage": {
            "voiceMinutesUsed": round(voice_used / 60, 1), "voiceMinutesQuota": current.tenant.voice_minutes_quota,
            "leadsUsed": int(leads_used), "leadQuota": current.tenant.lead_quota,
        },
    }


# The journey a seller makes through the app, in order. The dashboard draws it as a
# strip and points at the first stage still to do.
JOURNEY = ("find", "check", "practise", "call", "review", "follow_up")


@router.get("/journey")
async def journey(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """How far this workspace has got through the journey, from its own data (all time).

    `callBlocker` says why AI calling cannot start yet, so the dashboard can point at
    what unlocks it instead of at a Campaigns page that would refuse.
    """
    tid, tenant = current.tenant_id, current.tenant
    statuses = dict((await db.execute(select(Lead.status, func.count(Lead.id)).where(Lead.tenant_id == tid)
                                      .group_by(Lead.status))).all())

    async def calls(*where) -> int:
        return (await db.execute(select(func.count(Call.id)).where(Call.tenant_id == tid, *where))).scalar_one()

    counts = {
        "find": sum(statuses.values()),
        # Anything past "new" means someone looked at it: reviewed, added to a campaign, called…
        "check": sum(n for s, n in statuses.items() if s != "new"),
        "practise": await calls(Call.channel == "web"),
        "call": await calls(Call.channel == "phone"),
        # Sentiment is only set when the prospect actually spoke and the call was analysed.
        "review": await calls(Call.channel == "phone", Call.analyzed.is_(True), Call.sentiment.isnot(None)),
        "follow_up": statuses.get("interested", 0) + statuses.get("handed_off", 0),
    }

    return {
        "stages": [{"key": k, "count": counts[k], "done": counts[k] > 0} for k in JOURNEY],
        "callBlocker": await calling_blocker(db, tenant),
        "leadGenEnabled": tenant.lead_gen_enabled,
    }
