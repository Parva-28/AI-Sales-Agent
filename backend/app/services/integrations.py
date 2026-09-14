"""
Outbound integrations: HMAC-signed webhooks (Zapier / any CRM) and HubSpot CRM
sync. Deliveries run in the background from data snapshots, so they never block
or depend on the caller's transaction.
"""

import asyncio
import hashlib
import hmac
import json
import logging
from typing import Any, Optional

import httpx

from app.core.security import decrypt_secret
from app.models.db_models import Tenant, utcnow

logger = logging.getLogger(__name__)
HUBSPOT_API = "https://api.hubapi.com"
_tasks: set[asyncio.Task] = set()


def _spawn(coro) -> None:
    task = asyncio.create_task(coro)
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def deliver_webhook(url: str, secret: str, tenant_id: str, event: str, data: dict[str, Any]) -> tuple[bool, str]:
    body = json.dumps({"event": event, "occurredAt": utcnow().isoformat(), "workspaceId": tenant_id, "data": data},
                      default=str).encode()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, content=body, headers={
                "Content-Type": "application/json",
                "X-ASA-Event": event,
                "X-ASA-Signature": sign(secret, body),
            })
        ok = 200 <= resp.status_code < 300
        if not ok:
            logger.warning("Webhook %s -> %s returned %s", event, url, resp.status_code)
        return ok, f"HTTP {resp.status_code}"
    except httpx.HTTPError as e:
        logger.warning("Webhook %s -> %s failed: %s", event, url, e)
        return False, type(e).__name__


# ───────────────────────────── HubSpot ─────────────────────────────

class HubSpotError(Exception):
    pass


def _hs_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


async def hubspot_verify(token: str) -> None:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{HUBSPOT_API}/crm/v3/objects/contacts", params={"limit": 1}, headers=_hs_headers(token))
    if resp.status_code != 200:
        raise HubSpotError("HubSpot rejected the token. Use a private-app token with CRM contacts read/write scopes.")


async def hubspot_list_contacts(token: str, max_records: int = 1000) -> list[dict[str, Any]]:
    props = "firstname,lastname,email,phone,mobilephone,company,jobtitle,country,city,website"
    out: list[dict[str, Any]] = []
    after: Optional[str] = None
    async with httpx.AsyncClient(timeout=20.0) as client:
        while len(out) < max_records:
            params: dict[str, Any] = {"limit": 100, "properties": props}
            if after:
                params["after"] = after
            resp = await client.get(f"{HUBSPOT_API}/crm/v3/objects/contacts", params=params, headers=_hs_headers(token))
            if resp.status_code != 200:
                raise HubSpotError(f"HubSpot contacts request failed ({resp.status_code}).")
            body = resp.json()
            out.extend(r.get("properties", {}) | {"hs_id": r.get("id")} for r in body.get("results", []))
            after = (body.get("paging") or {}).get("next", {}).get("after")
            if not after:
                break
    return out[:max_records]


async def hubspot_push(token: str, lead: dict[str, Any], note: str) -> str:
    """Create or update the contact, then attach a note with the AI call outcome."""
    name = (lead.get("prospectName") or "").split(" ", 1)
    props = {k: v for k, v in {
        "firstname": name[0] if name and name[0] else None,
        "lastname": name[1] if len(name) > 1 else None,
        "email": lead.get("email"),
        "phone": lead.get("phone"),
        "company": lead.get("companyName"),
        "jobtitle": lead.get("title"),
        "website": lead.get("companyWebsite"),
        "hs_lead_status": "IN_PROGRESS",
    }.items() if v}
    async with httpx.AsyncClient(timeout=20.0) as client:
        contact_id = None
        if lead.get("email"):
            search = await client.post(f"{HUBSPOT_API}/crm/v3/objects/contacts/search", headers=_hs_headers(token), json={
                "filterGroups": [{"filters": [{"propertyName": "email", "operator": "EQ", "value": lead["email"]}]}], "limit": 1})
            if search.status_code == 200 and search.json().get("results"):
                contact_id = search.json()["results"][0]["id"]
        if contact_id:
            resp = await client.patch(f"{HUBSPOT_API}/crm/v3/objects/contacts/{contact_id}", headers=_hs_headers(token), json={"properties": props})
        else:
            resp = await client.post(f"{HUBSPOT_API}/crm/v3/objects/contacts", headers=_hs_headers(token), json={"properties": props})
            if resp.status_code == 400 and "hs_lead_status" in props:  # property disabled in some portals
                props.pop("hs_lead_status")
                resp = await client.post(f"{HUBSPOT_API}/crm/v3/objects/contacts", headers=_hs_headers(token), json={"properties": props})
            if resp.status_code in (200, 201):
                contact_id = resp.json()["id"]
        if not contact_id:
            raise HubSpotError(f"Could not create the HubSpot contact ({resp.status_code}).")
        await client.post(f"{HUBSPOT_API}/crm/v3/objects/notes", headers=_hs_headers(token), json={
            "properties": {"hs_timestamp": utcnow().isoformat(), "hs_note_body": note},
            # 202 = HubSpot-defined note → contact association
            "associations": [{"to": {"id": contact_id}, "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 202}]}],
        })
    return contact_id


def call_note(lead: dict[str, Any], call: dict[str, Any]) -> str:
    q = call.get("qualification") or {}
    parts = [
        f"<b>AI Sales Agent — {call.get('interestLevel', 'unknown')} prospect (interest {call.get('interestScore', 0)}/100)</b>",
        call.get("summary") or "",
        f"<b>Next-best action:</b> {call.get('nextBestAction') or '—'}",
        "<b>Qualification:</b> " + "; ".join(f"{k}: {v}" for k, v in q.items()),
        f"Source: {lead.get('sourcePlatform') or ''} {lead.get('sourceUrl') or ''}",
    ]
    return "<br>".join(p for p in parts if p)


# ───────────────────────────── Event fan-out ─────────────────────────────

def emit(tenant: Tenant, event: str, data: dict[str, Any], lead: Optional[dict] = None, call: Optional[dict] = None) -> None:
    """Fire-and-forget delivery to the tenant's webhook and (for hot prospects) HubSpot."""
    if tenant.webhook_url and tenant.webhook_secret_enc:
        _spawn(deliver_webhook(tenant.webhook_url, decrypt_secret(tenant.webhook_secret_enc), tenant.id, event, data))
    if event == "prospect.interested" and tenant.hubspot_token_enc and lead and call:
        token = decrypt_secret(tenant.hubspot_token_enc)

        async def push():
            try:
                await hubspot_push(token, lead, call_note(lead, call))
            except (HubSpotError, httpx.HTTPError) as e:
                logger.warning("HubSpot push failed for lead %s: %s", lead.get("id"), e)

        _spawn(push())
