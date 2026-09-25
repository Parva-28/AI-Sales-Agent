"""
Billing router — plans, subscription usage, and plan changes through Stripe
Checkout. Paid plan changes require a configured payment provider.
"""

from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify, usage_by_kind_this_month
from app.core.entitlements import discovery_interval_hours, trial_expired
from app.core.security import CurrentUser, client_ip, get_current_user, require_owner
from app.core.serializers import tenant_out
from app.db import get_db
from app.models.db_models import Tenant, utcnow

router = APIRouter(prefix="/billing", tags=["Billing"])

PLANS: dict[str, dict[str, Any]] = {
    "trial": {"name": "Free Trial", "priceMonthly": 0, "leads": 100, "voiceMinutes": 30, "seats": 1,
              "continuousDiscovery": True, "ownTelephony": False,
              "features": ["AI business understanding", "100 discovered leads", "Continuous discovery (daily)", "30 AI voice minutes", "CSV import & export"]},
    "starter": {"name": "Starter", "priceMonthly": 49, "leads": 500, "voiceMinutes": 150, "seats": 2,
                "continuousDiscovery": True, "ownTelephony": False,
                "features": ["500 leads / month", "Continuous discovery (every 12 hours)", "150 AI voice minutes", "All discovery sources", "Multilingual AI calling", "2 seats"]},
    "growth": {"name": "Growth", "priceMonthly": 199, "leads": 2500, "voiceMinutes": 800, "seats": 10,
               "continuousDiscovery": True, "ownTelephony": True,
               "features": ["2,500 leads / month", "800 AI voice minutes", "Continuous discovery (every 6 hours)", "Bring your own Twilio",
                            "Recurring campaigns", "10 seats"]},
    "enterprise": {"name": "Enterprise", "priceMonthly": 799, "leads": 15000, "voiceMinutes": 5000, "seats": 50,
                   "continuousDiscovery": True, "ownTelephony": True,
                   "features": ["15,000 leads / month", "Continuous discovery (every 2 hours)", "5,000 AI voice minutes", "Priority support", "50 seats",
                                "Audit & compliance exports"]},
}


# Usage-based pricing, per the brief: voice minutes, contacts and API calls. A plan's price
# covers its allowance; usage beyond it — an administrator can raise a workspace's quota
# above its plan — is charged per unit at these rates.
USAGE_RATES = {"voiceMinutes": 0.12, "contacts": 0.05, "apiCalls": 0.002}
API_ALLOWANCE = {"trial": 500, "starter": 5000, "growth": 50000, "enterprise": 500000}


def apply_plan(tenant: Tenant, plan_id: str) -> None:
    plan = PLANS[plan_id]
    tenant.plan = plan_id
    tenant.lead_quota = plan["leads"]
    tenant.voice_minutes_quota = plan["voiceMinutes"]
    if not plan["continuousDiscovery"]:
        tenant.continuous_discovery = False
    if not plan["ownTelephony"]:
        tenant.telephony_mode = "platform"


def payment_provider() -> str | None:
    if settings.stripe_secret_key:
        return "stripe"
    return "invoice" if settings.manual_billing else None


@router.get("/plans")
async def plans():
    return [{"id": pid, **p, "discoveryIntervalHours": discovery_interval_hours(pid)} for pid, p in PLANS.items()]


@router.get("/subscription")
async def subscription(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    t = current.tenant
    used = await usage_by_kind_this_month(
        db, t.id, ("lead_created", "voice_seconds", "ai_request", "discovery_run", "api_request"))
    return {
        "tenant": tenant_out(t),
        "plan": {"id": t.plan, **PLANS.get(t.plan, PLANS["trial"]), "discoveryIntervalHours": discovery_interval_hours(t.plan)},
        "trialExpired": trial_expired(t),
        "usage": {
            "leads": int(used["lead_created"]),
            "voiceMinutes": round(used["voice_seconds"] / 60, 1),
            "aiRequests": int(used["ai_request"]),
            "discoveryRuns": int(used["discovery_run"]),
            "apiRequests": int(used["api_request"]),
        },
        "paymentProvider": payment_provider(),
    }


@router.get("/estimate")
async def usage_estimate(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """This month's charges so far: the plan price plus any usage beyond its allowance.

    An estimate, and labelled as one — nothing is charged until payment is connected.
    """
    t = current.tenant
    plan = PLANS.get(t.plan, PLANS["trial"])
    month = await usage_by_kind_this_month(db, t.id, ("voice_seconds", "lead_created", "api_request"))
    used = {
        "voiceMinutes": round(month["voice_seconds"] / 60, 1),
        "contacts": int(month["lead_created"]),
        "apiCalls": int(month["api_request"]),
    }
    included = {"voiceMinutes": plan["voiceMinutes"], "contacts": plan["leads"],
                "apiCalls": API_ALLOWANCE.get(t.plan, API_ALLOWANCE["trial"])}
    lines = []
    for unit in ("voiceMinutes", "contacts", "apiCalls"):
        overage = max(0, used[unit] - included[unit])
        lines.append({"unit": unit, "used": used[unit], "included": included[unit], "overage": round(overage, 1),
                      "rate": USAGE_RATES[unit], "amount": round(overage * USAGE_RATES[unit], 2)})
    usage_total = round(sum(line["amount"] for line in lines), 2)
    return {"currency": settings.billing_currency, "plan": t.plan, "base": plan["priceMonthly"], "lines": lines,
            "usageTotal": usage_total, "total": round(plan["priceMonthly"] + usage_total, 2),
            "period": utcnow().strftime("%B %Y"), "paymentConnected": bool(settings.stripe_secret_key)}


class PlanChange(BaseModel):
    plan: str


@router.post("/change-plan")
async def change_plan(body: PlanChange, request: Request, current: CurrentUser = Depends(require_owner),
                      db: AsyncSession = Depends(get_db)):
    if body.plan not in PLANS or body.plan == "trial":
        raise HTTPException(400, "Choose a paid plan.")
    plan = PLANS[body.plan]
    if settings.stripe_secret_key:
        data = {
            "mode": "subscription",
            "success_url": f"{settings.frontend_url}/plans?checkout=success&session_id={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{settings.frontend_url}/plans?checkout=cancelled",
            "customer_email": current.user.email,
            "client_reference_id": current.tenant_id,
            "metadata[tenant_id]": current.tenant_id,
            "metadata[plan]": body.plan,
            "line_items[0][quantity]": "1",
            "line_items[0][price_data][currency]": settings.billing_currency,
            "line_items[0][price_data][unit_amount]": str(plan["priceMonthly"] * 100),
            "line_items[0][price_data][recurring][interval]": "month",
            "line_items[0][price_data][product_data][name]": f"AI Sales Agent — {plan['name']}",
        }
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post("https://api.stripe.com/v1/checkout/sessions", data=data,
                                     auth=(settings.stripe_secret_key, ""))
        if resp.status_code != 200:
            raise HTTPException(502, "Could not start checkout with the payment provider.")
        return {"checkoutUrl": resp.json()["url"]}

    if settings.manual_billing:
        # Billed by invoice outside the platform: the plan applies now, nothing is charged
        # here, and the audit trail says so.
        previous = current.tenant.plan
        apply_plan(current.tenant, body.plan)
        audit(db, "billing.plan_changed", tenant_id=current.tenant_id, actor_user_id=current.id,
              actor_email=current.user.email, detail={"plan": body.plan, "from": previous, "payment": "invoice"},
              ip=client_ip(request))
        notify(db, current.tenant_id, "billing.upgraded", f"You're on {plan['name']}",
               f"Billed by invoice at {plan['priceMonthly']} {settings.billing_currency.upper()}/month. No card was charged.",
               "/plans")
        await db.commit()
        return {"tenant": tenant_out(current.tenant), "invoiced": True}

    raise HTTPException(503, "Paid plan changes are unavailable because payment processing is not configured. Contact the platform administrator. Your current plan has not changed.")


@router.post("/confirm")
async def confirm_checkout(session_id: str, current: CurrentUser = Depends(require_owner), db: AsyncSession = Depends(get_db)):
    if not settings.stripe_secret_key:
        raise HTTPException(400, "No payment provider configured.")
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(f"https://api.stripe.com/v1/checkout/sessions/{session_id}", auth=(settings.stripe_secret_key, ""))
    if resp.status_code != 200:
        raise HTTPException(400, "Checkout session not found.")
    session = resp.json()
    meta = session.get("metadata") or {}
    if meta.get("tenant_id") != current.tenant_id or session.get("payment_status") != "paid":
        raise HTTPException(402, "Payment has not been completed.")
    if current.tenant.plan != meta.get("plan") and meta.get("plan") in PLANS:
        apply_plan(current.tenant, meta["plan"])
        audit(db, "billing.plan_changed", tenant_id=current.tenant_id, actor_user_id=current.id,
              actor_email=current.user.email, detail={"plan": meta["plan"], "payment": "stripe", "session": session_id})
        notify(db, current.tenant_id, "billing.upgraded", f"You're on {PLANS[meta['plan']]['name']}", "Thanks for subscribing!", "/plans")
        await db.commit()
    return tenant_out(current.tenant)
