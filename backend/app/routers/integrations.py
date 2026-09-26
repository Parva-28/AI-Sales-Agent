"""
Integrations router — webhooks, CRMs (HubSpot, Zoho CRM and Pipedrive: connect,
import contacts, push prospects), workspace API keys, and the public leads API
used by other CRMs and Zapier.
"""

import hashlib
import secrets
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.activity import audit, record_usage
from app.core.entitlements import remaining_lead_quota
from app.core.security import CurrentUser, client_ip, decrypt_secret, encrypt_secret, get_current_user, require_owner
from app.core.serializers import call_out, lead_out
from app.db import get_db
from app.models.db_models import Call, Delivery, Lead, Tenant, utcnow
from app.services import crm, enrichment
from app.services.crm import CrmError
from app.services.integrations import HubSpotError, call_note, deliver_webhook, hubspot_verify, lead_note
from app.services.phones import normalize_phone, phone_digits
from app.services.timezones import resolve_timezone
from app.services.web_fetch import FetchError, _assert_public_host

router = APIRouter(prefix="/integrations", tags=["Integrations"])
public_router = APIRouter(prefix="/public", tags=["Public API"])


async def _status(db: AsyncSession, t: Tenant) -> dict:
    return {
        "webhookUrl": t.webhook_url,
        "hubspotConnected": bool(t.hubspot_token_enc),
        "crms": await crm.status(db, t),
        "zoho": {"regions": crm.zoho_regions(), "scopes": crm.ZOHO_SCOPES},
        "apiKeyPrefix": t.api_key_prefix,
        "events": ["prospect.interested", "call.analyzed", "discovery.completed"],
    }


@router.get("")
async def status(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _status(db, current.tenant)


# ───────────────────────────── Webhooks ─────────────────────────────

class WebhookIn(BaseModel):
    url: Optional[str] = None


@router.put("/webhook")
async def set_webhook(body: WebhookIn, request: Request, current: CurrentUser = Depends(require_owner),
                      db: AsyncSession = Depends(get_db)):
    t = current.tenant
    if not body.url:
        t.webhook_url, t.webhook_secret_enc = None, None
        await db.commit()
        return {**await _status(db, t), "secret": None}
    if not body.url.startswith("https://"):
        raise HTTPException(400, "Webhook URL must use https://")
    try:
        await _assert_public_host(body.url)
    except FetchError as e:
        raise HTTPException(400, str(e))
    secret = "whsec_" + secrets.token_urlsafe(24)
    t.webhook_url, t.webhook_secret_enc = body.url, encrypt_secret(secret)
    audit(db, "integration.webhook_set", tenant_id=t.id, actor_user_id=current.id, actor_email=current.user.email,
          detail={"url": body.url}, ip=client_ip(request))
    await db.commit()
    # The signing secret is shown once; verify deliveries with HMAC-SHA256 of the raw body.
    return {**await _status(db, t), "secret": secret}


@router.post("/webhook/test")
async def test_webhook(current: CurrentUser = Depends(require_owner)):
    t = current.tenant
    if not (t.webhook_url and t.webhook_secret_enc):
        raise HTTPException(400, "Set a webhook URL first.")
    ok, detail = await deliver_webhook(t.webhook_url, decrypt_secret(t.webhook_secret_enc), t.id, "test.ping",
                                       {"message": "Webhook connected to AI Sales Agent"})
    return {"delivered": ok, "detail": detail}


# ───────────────────────────── HubSpot ─────────────────────────────

class HubSpotIn(BaseModel):
    token: str


@router.put("/hubspot")
async def connect_hubspot(body: HubSpotIn, request: Request, current: CurrentUser = Depends(require_owner),
                          db: AsyncSession = Depends(get_db)):
    try:
        await hubspot_verify(body.token.strip())
    except HubSpotError as e:
        raise HTTPException(400, str(e))
    current.tenant.hubspot_token_enc = encrypt_secret(body.token.strip())
    audit(db, "integration.hubspot_connected", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, ip=client_ip(request))
    await db.commit()
    return await _status(db, current.tenant)


@router.delete("/hubspot")
async def disconnect_hubspot(current: CurrentUser = Depends(require_owner), db: AsyncSession = Depends(get_db)):
    current.tenant.hubspot_token_enc = None
    await db.commit()
    return await _status(db, current.tenant)


@router.post("/hubspot/import")
async def import_hubspot(request: Request, defaultCountryCode: str = "", current: CurrentUser = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    return await _import(db, current, "hubspot", defaultCountryCode, request)


@router.post("/hubspot/push/{lead_id}")
async def push_lead(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return {"hubspotContactId": (await _push(db, current, "hubspot", lead_id))["externalId"]}


# ───────────────────────────── Zoho CRM and Pipedrive ─────────────────────────────
#
# The same four actions as HubSpot. Connecting checks the credentials against the
# CRM itself before anything is stored, so a card that says "connected" is one
# that has already answered.

SOURCE_NAMES = {"hubspot": "HubSpot CRM", "zoho": "Zoho CRM", "pipedrive": "Pipedrive CRM"}


class ZohoIn(BaseModel):
    region: str = "in"
    clientId: str
    clientSecret: str
    code: str


class PipedriveIn(BaseModel):
    companyDomain: str
    apiToken: str


def _known(provider: str) -> None:
    if provider not in crm.PROVIDERS:
        raise HTTPException(404, "Unknown CRM")


@router.put("/crm/zoho")
async def connect_zoho(body: ZohoIn, request: Request, current: CurrentUser = Depends(require_owner),
                       db: AsyncSession = Depends(get_db)):
    try:
        conn = await crm.connect_zoho(db, current.tenant, body.region, body.clientId, body.clientSecret, body.code)
    except CrmError as e:
        raise HTTPException(400, str(e))
    except httpx.HTTPError:
        raise HTTPException(502, "Zoho did not answer. Try again in a moment.")
    audit(db, "integration.zoho_connected", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, detail={"account": conn.account_label, "region": body.region},
          ip=client_ip(request))
    await db.commit()
    return await _status(db, current.tenant)


@router.put("/crm/pipedrive")
async def connect_pipedrive(body: PipedriveIn, request: Request, current: CurrentUser = Depends(require_owner),
                            db: AsyncSession = Depends(get_db)):
    try:
        conn = await crm.connect_pipedrive(db, current.tenant, body.companyDomain, body.apiToken)
    except CrmError as e:
        raise HTTPException(400, str(e))
    except httpx.HTTPError:
        raise HTTPException(502, "Pipedrive did not answer. Try again in a moment.")
    audit(db, "integration.pipedrive_connected", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, detail={"account": conn.account_label}, ip=client_ip(request))
    await db.commit()
    return await _status(db, current.tenant)


@router.delete("/crm/{provider}")
async def disconnect_crm(provider: str, request: Request, current: CurrentUser = Depends(require_owner),
                         db: AsyncSession = Depends(get_db)):
    _known(provider)
    await crm.disconnect(db, current.tenant, provider)
    audit(db, f"integration.{provider}_disconnected", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, ip=client_ip(request))
    await db.commit()
    return await _status(db, current.tenant)


@router.post("/crm/{provider}/import")
async def import_crm(provider: str, request: Request, defaultCountryCode: str = "",
                     current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await _import(db, current, provider, defaultCountryCode, request)


@router.post("/crm/{provider}/push/{lead_id}")
async def push_crm(provider: str, lead_id: str, current: CurrentUser = Depends(get_current_user),
                   db: AsyncSession = Depends(get_db)):
    return await _push(db, current, provider, lead_id)


async def _import(db: AsyncSession, current: CurrentUser, provider: str, default_country_code: str,
                  request: Request) -> dict:
    """Bring a CRM's contacts in as leads: deduplicated by phone or email, within the lead quota."""
    _known(provider)
    try:
        contacts = await crm.list_contacts(db, current.tenant, provider)
    except crm.NotConnected as e:
        raise HTTPException(400, str(e))
    except CrmError as e:
        await db.commit()  # keeps the connection's last error for the Settings card
        raise HTTPException(502, str(e))
    existing = set((await db.execute(select(Lead.dedupe_key).where(Lead.tenant_id == current.tenant_id))).scalars().all())
    quota = await remaining_lead_quota(db, current.tenant)
    created = duplicates = skipped = 0
    imported: list[Lead] = []
    for c in contacts:
        phone = normalize_phone(c["phone"], default_country_code)
        email = (c["email"] or "").lower() or None
        if not phone and not email:
            skipped += 1
            continue
        key = f"phone:{phone_digits(phone)}" if phone else f"email:{email}"
        if key in existing:
            duplicates += 1
            continue
        if created >= quota:
            break
        existing.add(key)
        name = " ".join(x for x in (c["first_name"], c["last_name"]) if x) or None
        imported.append(Lead(
            tenant_id=current.tenant_id, origin="crm", dedupe_key=key, prospect_name=name, title=c["title"],
            company_name=c["company"], company_website=c["website"], email=email, phone=phone,
            location=c["city"], country=c["country"],
            timezone=resolve_timezone(None, c["country"], c["city"], phone),
            source_platform=SOURCE_NAMES[provider], source_url=c["ref"],
            field_sources={"crm": provider}, data_confidence="high",
        ))
        db.add(imported[-1])
        created += 1
    queued = 0
    if created:
        record_usage(db, current.tenant_id, "lead_created", created)
        await db.flush()
        queued = enrichment.enqueue_new_leads(db, current.tenant_id, imported)
    audit(db, f"integration.{provider}_import", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, detail={"created": created, "duplicates": duplicates}, ip=client_ip(request))
    await db.commit()
    if queued:
        enrichment.run_soon()
    return {"fetched": len(contacts), "created": created, "duplicates": duplicates, "skipped": skipped}


async def _push(db: AsyncSession, current: CurrentUser, provider: str, lead_id: str) -> dict:
    """Send one lead to a CRM with a note: its latest AI call summary, or the original post."""
    _known(provider)
    lead = await db.get(Lead, lead_id)
    if not lead or lead.tenant_id != current.tenant_id:
        raise HTTPException(404, "Lead not found")
    call = (await db.execute(select(Call).where(Call.lead_id == lead.id, Call.analyzed.is_(True))
                             .order_by(Call.created_at.desc()).limit(1))).scalar_one_or_none()
    lead_d = lead_out(lead)
    note = call_note(lead_d, call_out(call)) if call else lead_note(lead_d)
    try:
        external_id = await crm.push(db, current.tenant, provider, lead_d, note)
    except crm.NotConnected as e:
        raise HTTPException(400, str(e))
    except CrmError as e:
        await db.commit()
        raise HTTPException(502, str(e))
    audit(db, f"integration.{provider}_push", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id, detail={"externalId": external_id})
    await db.commit()
    return {"provider": provider, "externalId": external_id}


# ───────────────────────────── API keys ─────────────────────────────

def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


# ───────────────────────────── Delivery history ─────────────────────────────
#
# Every event queued for a webhook or CRM is kept with what happened to it, so a
# workspace can see whether its CRM actually received a prospect — and retry.

def _delivery_out(d: Delivery) -> dict:
    return {
        "id": d.id,
        "target": d.target,
        "event": d.event,
        "status": d.status,
        "attempts": d.attempts,
        "endpoint": d.endpoint,
        "lastError": d.last_error,
        "nextAttemptAt": d.next_attempt_at.isoformat() if d.status == "pending" else None,
        "deliveredAt": d.delivered_at.isoformat() if d.delivered_at else None,
        "createdAt": d.created_at.isoformat(),
    }


@router.get("/deliveries")
async def list_deliveries(status: Optional[str] = None, limit: int = 25,
                          current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Recent deliveries, newest first, with a count per state."""
    query = select(Delivery).where(Delivery.tenant_id == current.tenant_id)
    if status in ("pending", "delivered", "failed"):
        query = query.where(Delivery.status == status)
    rows = (await db.execute(query.order_by(Delivery.created_at.desc())
                             .limit(max(1, min(limit, 100))))).scalars().all()
    counts = dict((await db.execute(select(Delivery.status, func.count()).where(
        Delivery.tenant_id == current.tenant_id).group_by(Delivery.status))).all())
    return {
        "deliveries": [_delivery_out(d) for d in rows],
        "counts": {state: counts.get(state, 0) for state in ("pending", "delivered", "failed")},
        "schedulerRunning": settings.run_scheduler,
    }


@router.post("/deliveries/{delivery_id}/retry")
async def retry_delivery(delivery_id: str, request: Request,
                         current: CurrentUser = Depends(require_owner),
                         db: AsyncSession = Depends(get_db)):
    """Try a given-up delivery again now — after fixing the URL or reconnecting the CRM."""
    delivery = await db.get(Delivery, delivery_id)
    if not delivery or delivery.tenant_id != current.tenant_id:
        raise HTTPException(404, "Delivery not found")
    if delivery.status == "delivered":
        raise HTTPException(400, "This event was already delivered.")
    delivery.status, delivery.attempts, delivery.last_error = "pending", 0, ""
    delivery.next_attempt_at, delivery.lease_until = utcnow(), None
    audit(db, "integration.delivery_retried", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="delivery", target_id=delivery_id, ip=client_ip(request))
    await db.commit()
    return _delivery_out(delivery)


@router.post("/api-key")
async def rotate_api_key(request: Request, current: CurrentUser = Depends(require_owner), db: AsyncSession = Depends(get_db)):
    key = "asa_live_" + secrets.token_urlsafe(24)
    current.tenant.api_key_hash, current.tenant.api_key_prefix = _hash(key), key[:13]
    audit(db, "integration.api_key_rotated", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, ip=client_ip(request))
    await db.commit()
    return {**await _status(db, current.tenant), "apiKey": key}  # shown once


async def api_key_tenant(x_api_key: Optional[str] = Header(None, alias="X-API-Key"), db: AsyncSession = Depends(get_db)) -> Tenant:
    if not x_api_key:
        raise HTTPException(401, "Missing X-API-Key header")
    tenant = (await db.execute(select(Tenant).where(Tenant.api_key_hash == _hash(x_api_key)))).scalar_one_or_none()
    if not tenant or tenant.status != "active":
        raise HTTPException(401, "Invalid API key")
    return tenant


class PublicLead(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    requirement: Optional[str] = None
    sourceUrl: Optional[str] = None
    language: Optional[str] = None


@public_router.post("/leads")
async def public_create_leads(leads: list[PublicLead], tenant: Tenant = Depends(api_key_tenant), db: AsyncSession = Depends(get_db)):
    """Push leads from a CRM, form or Zapier. Deduplicated by phone/email."""
    existing = set((await db.execute(select(Lead.dedupe_key).where(Lead.tenant_id == tenant.id))).scalars().all())
    created, results = 0, []
    pushed: list[Lead] = []
    for item in leads[:500]:
        phone = normalize_phone(item.phone) if item.phone else None
        email = item.email.lower() if item.email else None
        if not phone and not email:
            results.append({"status": "invalid", "reason": "phone or email required"})
            continue
        key = f"phone:{phone_digits(phone)}" if phone else f"email:{email}"
        if key in existing:
            results.append({"status": "duplicate"})
            continue
        existing.add(key)
        lead = Lead(tenant_id=tenant.id, origin="crm", dedupe_key=key, prospect_name=item.name, company_name=item.company,
                    title=item.title, email=email, phone=phone, country=item.country, requirement_text=item.requirement or "",
                    source_url=item.sourceUrl, preferred_language=item.language, source_platform="API",
                    timezone=resolve_timezone(None, item.country, None, phone), field_sources={"api": "customer_api"},
                    data_confidence="high")
        db.add(lead)
        await db.flush()
        pushed.append(lead)
        created += 1
        results.append({"status": "created", "id": lead.id})
    queued = 0
    if created:
        record_usage(db, tenant.id, "lead_created", created)
        queued = enrichment.enqueue_new_leads(db, tenant.id, pushed)
    record_usage(db, tenant.id, "api_request", 1)
    await db.commit()
    if queued:
        enrichment.run_soon()
    return {"created": created, "results": results}


@public_router.get("/leads")
async def public_list_leads(status: Optional[str] = None, tenant: Tenant = Depends(api_key_tenant),
                            db: AsyncSession = Depends(get_db)):
    """Pull leads (e.g. interested prospects) into a CRM."""
    q = select(Lead).where(Lead.tenant_id == tenant.id)
    if status:
        q = q.where(Lead.status.in_(status.split(",")))
    rows = (await db.execute(q.order_by(Lead.updated_at.desc()).limit(200))).scalars().all()
    record_usage(db, tenant.id, "api_request", 1)
    await db.commit()
    return [lead_out(l) for l in rows]
