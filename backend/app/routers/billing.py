"""
Billing router — plans, subscription usage, and plan changes through Stripe
Checkout (when STRIPE_SECRET_KEY is set) or directly (when it isn't).
"""

from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, notify, usage_this_month
from app.core.entitlements import trial_expired
from app.core.security import CurrentUser, client_ip, get_current_user, require_owner
from app.core.serializers import tenant_out
from app.db import get_db
from app.models.db_models import Tenant

router = APIRouter(prefix="/billing", tags=["Billing"])

PLANS: dict[str, dict[str, Any]] = {
    "trial": {"name": "Free Trial", "priceMonthly": 0, "leads": 100, "voiceMinutes": 30, "seats": 1,
              "continuousDiscovery": False, "ownTelephony": False,
              "features": ["AI business understanding", "100 discovered leads", "30 AI voice minutes", "CSV import & export"]},
    "starter": {"name": "Starter", "priceMonthly": 49, "leads": 500, "voiceMinutes": 150, "seats": 2,
                "continuousDiscovery": False, "ownTelephony": False,
                "features": ["500 leads / month", "150 AI voice minutes", "All discovery sources", "Multilingual AI calling", "2 seats"]},
    "growth": {"name": "Growth", "priceMonthly": 199, "leads": 2500, "voiceMinutes": 800, "seats": 10,
               "continuousDiscovery": True, "ownTelephony": True,
               "features": ["2,500 leads / month", "800 AI voice minutes", "Continuous discovery", "Bring your own Twilio",
                            "Recurring campaigns", "10 seats"]},
    "enterprise": {"name": "Enterprise", "priceMonthly": 799, "leads": 15000, "voiceMinutes": 5000, "seats": 50,
                   "continuousDiscovery": True, "ownTelephony": True,
                   "features": ["15,000 leads / month", "5,000 AI voice minutes", "Priority support", "50 seats",
                                "Audit & compliance exports"]},
}


def apply_plan(tenant: Tenant, plan_id: str) -> None:
    plan = PLANS[plan_id]
    tenant.plan = plan_id
    tenant.lead_quota = plan["leads"]
    tenant.voice_minutes_quota = plan["voiceMinutes"]
    if not plan["continuousDiscovery"]:
        tenant.continuous_discovery = False
    if not plan["ownTelephony"]:
        tenant.telephony_mode = "platform"


@router.get("/plans")
async def plans():
    return [{"id": pid, **p} for pid, p in PLANS.items()]


@router.get("/subscription")
async def subscription(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    t = current.tenant
    return {
        "tenant": tenant_out(t),
        "plan": {"id": t.plan, **PLANS.get(t.plan, PLANS["trial"])},
        "trialExpired": trial_expired(t),
        "usage": {
            "leads": int(await usage_this_month(db, t.id, "lead_created")),
            "voiceMinutes": round(await usage_this_month(db, t.id, "voice_seconds") / 60, 1),
            "aiRequests": int(await usage_this_month(db, t.id, "ai_request")),
            "discoveryRuns": int(await usage_this_month(db, t.id, "discovery_run")),
        },
        "paymentProvider": "stripe" if settings.stripe_secret_key else None,
    }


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

    apply_plan(current.tenant, body.plan)
    audit(db, "billing.plan_changed", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="tenant", target_id=current.tenant_id, detail={"plan": body.plan, "payment": "none_configured"},
          ip=client_ip(request))
    await db.commit()
    return {"tenant": tenant_out(current.tenant), "checkoutUrl": None}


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
