"""
Outbound integrations: HMAC-signed webhooks (Zapier / any CRM) and HubSpot CRM
sync. These are the one-shot senders; app/services/delivery.py owns the durable
queue that decides what to send, when to retry and what the workspace sees.
"""

import hashlib
import hmac
import json
import logging
from typing import Any, Optional

import httpx

from app.models.db_models import utcnow

logger = logging.getLogger(__name__)
HUBSPOT_API = "https://api.hubapi.com"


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
    first, last = contact_name(lead)
    props = {k: v for k, v in {
        "firstname": first,
        "lastname": last,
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


def contact_name(lead: dict[str, Any]) -> tuple[Optional[str], Optional[str]]:
    """A readable HubSpot name. Most public posts carry no person's name; the record
    is then named for the company, or for where the post was found, never invented."""
    name = (lead.get("prospectName") or "").strip()
    if name:
        parts = name.split(" ", 1)
        return parts[0], parts[1] if len(parts) > 1 else None
    platform = (lead.get("sourcePlatform") or "").split(" (")[0].strip()
    if lead.get("companyName"):
        return lead["companyName"], f"(via {platform})" if platform else None
    return "Prospect", f"via {platform}" if platform else None


def lead_note(lead: dict[str, Any]) -> str:
    """What a salesperson needs about a lead that has not been called yet."""
    fit = lead.get("fit") or {}
    url = lead.get("sourceUrl") or ""
    link = f'<a href="{url}">{url}</a>' if url else ""
    parts = [
        f"<b>KHOJ.AI opportunity: {lead.get('requirementTitle') or 'public requirement'}</b>",
        f"Fit {fit.get('total', 0)}/100 ({fit.get('label') or ''}). {fit.get('reasoning') or ''}",
        "<b>Evidence:</b> " + " / ".join(f"\"{s}\"" for s in (lead.get("evidenceSnippets") or [])[:2])
        if lead.get("evidenceSnippets") else "",
        f"<b>Found on:</b> {lead.get('sourcePlatform') or ''} {link}",
        "" if (lead.get("email") or lead.get("phone")) else
        "<b>No public phone or email.</b> Reach them on the original post above, where they published the requirement.",
    ]
    return "<br>".join(p for p in parts if p)


def call_note(lead: dict[str, Any], call: dict[str, Any]) -> str:
    q = call.get("qualification") or {}
    parts = [
        f"<b>AI Sales Agent — {call.get('interestLevel', 'unknown')} prospect (interest {call.get('interestScore', 0)}/100)</b>",
        f"<b>Meeting booked:</b> {call['meetingAt']} (UTC)" if call.get("meetingAt") else "",
        call.get("summary") or "",
        f"<b>Next-best action:</b> {call.get('nextBestAction') or '—'}",
        "<b>Qualification:</b> " + "; ".join(f"{k}: {v}" for k, v in q.items()),
        f"Source: {lead.get('sourcePlatform') or ''} {lead.get('sourceUrl') or ''}",
    ]
    return "<br>".join(p for p in parts if p)
