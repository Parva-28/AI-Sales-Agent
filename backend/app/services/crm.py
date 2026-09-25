"""
CRMs behind one set of actions: HubSpot, Zoho CRM and Pipedrive.

Every connected CRM does the same four things: check its credentials, import its
contacts as leads, take a lead with a note, and receive each prospect who turns
interested (queued by app/services/delivery.py). HubSpot keeps its token on the
workspace, as it always has; the CRMs added since keep theirs in `crm_connections`.

Credentials leave this module only in the auth header of a request to that CRM's
own API. Errors quote what the CRM said and what to do about it, never a token.
"""

import html
import json
import logging
import re
from datetime import timedelta
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_secret, encrypt_secret
from app.models.db_models import CrmConnection, Tenant, utcnow
from app.services import integrations

logger = logging.getLogger(__name__)

PROVIDERS: dict[str, str] = {"hubspot": "HubSpot", "zoho": "Zoho CRM", "pipedrive": "Pipedrive"}
# Kept in crm_connections; HubSpot's token lives on the tenant row.
STORED = ("zoho", "pipedrive")
MAX_IMPORT = 1000


class CrmError(Exception):
    """What went wrong, in words the workspace can act on. Never carries a secret."""


class NotConnected(CrmError):
    """The workspace has not connected this CRM."""


def _http() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=20.0)


def _body(resp: httpx.Response) -> dict[str, Any]:
    try:
        data = resp.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def plain_text(note_html: str) -> str:
    """The HubSpot-style HTML note as plain text, for a CRM that shows tags literally."""
    text = re.sub(r"<br\s*/?>", "\n", note_html or "", flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def _platform(lead: dict[str, Any]) -> str:
    return (lead.get("sourcePlatform") or "").split(" (")[0].strip()


def _person_name(lead: dict[str, Any]) -> tuple[str, str]:
    """(first, last) from the prospect's own name; empty when the post gave none."""
    name = (lead.get("prospectName") or "").strip()
    first, _, last = name.partition(" ")
    return (first, last) if last else ("", first)


def _record_name(lead: dict[str, Any]) -> str:
    """What to call a record whose post named no person: the company, or where it was found."""
    platform = _platform(lead)
    return lead.get("companyName") or (f"Prospect via {platform}" if platform else "Prospect")


def _contact(ref: str, **fields: Any) -> dict[str, Any]:
    """A CRM contact in the shape the importer reads, whatever CRM it came from."""
    keys = ("first_name", "last_name", "email", "phone", "company", "title", "website", "city", "country")
    return {"ref": ref, **{k: (str(fields[k]).strip() or None) if fields.get(k) else None for k in keys}}


# ───────────────────────────── Zoho CRM ─────────────────────────────
#
# A Self Client in the Zoho API console (api-console.zoho.<dc>) issues a grant code
# that lives for a few minutes. It is exchanged once for a refresh token, which
# mints access tokens that last an hour. Every data centre has its own accounts
# and API hosts, and a token only works against its own.

ZOHO_ACCOUNTS: dict[str, tuple[str, str]] = {
    "in": ("https://accounts.zoho.in", "India (zoho.in)"),
    "com": ("https://accounts.zoho.com", "United States (zoho.com)"),
    "eu": ("https://accounts.zoho.eu", "Europe (zoho.eu)"),
    "com.au": ("https://accounts.zoho.com.au", "Australia (zoho.com.au)"),
    "jp": ("https://accounts.zoho.jp", "Japan (zoho.jp)"),
    "ca": ("https://accounts.zohocloud.ca", "Canada (zohocloud.ca)"),
    "sa": ("https://accounts.zoho.sa", "Saudi Arabia (zoho.sa)"),
    "com.cn": ("https://accounts.zoho.com.cn", "China (zoho.com.cn)"),
}
ZOHO_SCOPES = "ZohoCRM.modules.ALL,ZohoCRM.org.READ,ZohoCRM.users.READ"
ZOHO_API_VERSION = "v8"
# The token response names the API host to use. It is trusted only if it is one of
# Zoho's, so a token is never sent anywhere else.
ZOHO_API_DOMAIN = re.compile(r"^https://www\.zohoapis\.(?:com|eu|in|com\.au|jp|sa|ca|com\.cn)$")
ZOHO_IMPORT_FIELDS = "First_Name,Last_Name,Email,Phone,Mobile,Company,Designation,Website,City,Country"
# Renew a little before Zoho's hour is up, so a token never expires mid-request.
TOKEN_MARGIN = timedelta(minutes=2)
# Fields a lead can do without. If Zoho refuses one of these (a malformed website,
# say), the lead is sent again without it rather than not at all.
ZOHO_OPTIONAL = ("Website", "Email", "Phone", "Designation", "City", "Country", "First_Name")

ZOHO_GRANT_ERRORS = {
    "invalid_code": "That code has expired or was already used. In the Zoho API console open Self Client → "
                    "Generate Code, create a new one and paste it within its time limit.",
    "invalid_client": "Zoho does not recognise that Client ID in this data centre. Check the Client ID, and that "
                      "the data centre matches where your Zoho account was created.",
    "invalid_client_secret": "The Client Secret does not match the Client ID.",
}


def zoho_regions() -> list[dict[str, str]]:
    return [{"id": key, "label": label} for key, (_, label) in ZOHO_ACCOUNTS.items()]


def _zoho_accounts(region: str) -> str:
    if region not in ZOHO_ACCOUNTS:
        raise CrmError("Choose the Zoho data centre your account was created in.")
    return ZOHO_ACCOUNTS[region][0]


def _zoho_error(body: dict[str, Any], status: int) -> str:
    code = str(body.get("code") or body.get("error") or "")
    if code == "OAUTH_SCOPE_MISMATCH":
        return ("The Zoho connection is missing a permission. Reconnect Zoho CRM and generate the code with "
                f"the scope {ZOHO_SCOPES}.")
    if code in ("INVALID_TOKEN", "AUTHENTICATION_FAILURE", "invalid_token"):
        return "Zoho no longer accepts this connection. Reconnect Zoho CRM in Settings → CRM & integrations."
    message = body.get("message") or f"HTTP {status}"
    return f"Zoho CRM refused the request: {message}" + (f" ({code})" if code else "")


async def _zoho_token(conn: CrmConnection, creds: dict[str, str], client: httpx.AsyncClient,
                      force: bool = False) -> str:
    """The current access token, renewed through the refresh token when it is due."""
    now = utcnow()
    if (not force and conn.access_token_enc and conn.access_expires_at
            and conn.access_expires_at > now + TOKEN_MARGIN):
        return decrypt_secret(conn.access_token_enc)
    resp = await client.post(f"{_zoho_accounts(creds['region'])}/oauth/v2/token", data={
        "grant_type": "refresh_token", "refresh_token": creds["refresh_token"],
        "client_id": creds["client_id"], "client_secret": creds["client_secret"],
    })
    body = _body(resp)
    token = body.get("access_token")
    if not token:
        raise CrmError("Zoho would not renew access for this connection "
                       f"({body.get('error') or resp.status_code}). Reconnect Zoho CRM in Settings.")
    conn.access_token_enc = encrypt_secret(token)
    conn.access_expires_at = now + timedelta(seconds=int(body.get("expires_in") or 3600))
    return token


async def _zoho(conn: CrmConnection, creds: dict[str, str], client: httpx.AsyncClient,
                method: str, path: str, **kwargs: Any) -> httpx.Response:
    """One Zoho CRM API call, renewing the access token once if Zoho says it lapsed."""
    url = f"{conn.api_base}/crm/{ZOHO_API_VERSION}{path}"
    token = await _zoho_token(conn, creds, client)
    resp = await client.request(method, url, headers={"Authorization": f"Zoho-oauthtoken {token}"}, **kwargs)
    if resp.status_code == 401 and _body(resp).get("code") == "INVALID_TOKEN":
        token = await _zoho_token(conn, creds, client, force=True)
        resp = await client.request(method, url, headers={"Authorization": f"Zoho-oauthtoken {token}"}, **kwargs)
    return resp


async def _zoho_org_name(conn: CrmConnection, creds: dict[str, str], client: httpx.AsyncClient) -> str:
    resp = await _zoho(conn, creds, client, "GET", "/org")
    body = _body(resp)
    if resp.status_code != 200:
        raise CrmError(_zoho_error(body, resp.status_code))
    org = (body.get("org") or [{}])[0]
    return str(org.get("company_name") or "Zoho CRM")


async def connect_zoho(db: AsyncSession, tenant: Tenant, region: str, client_id: str, client_secret: str,
                       code: str) -> CrmConnection:
    """Exchange a Self Client grant code, check the account answers, and keep the connection."""
    client_id, client_secret, code = client_id.strip(), client_secret.strip(), code.strip()
    if not (client_id and client_secret and code):
        raise CrmError("Enter the Client ID, the Client Secret and a freshly generated code.")
    accounts = _zoho_accounts(region)
    async with _http() as client:
        resp = await client.post(f"{accounts}/oauth/v2/token", data={
            "grant_type": "authorization_code", "client_id": client_id,
            "client_secret": client_secret, "code": code,
        })
        body = _body(resp)
        error = body.get("error")
        if error or not body.get("refresh_token"):
            raise CrmError(ZOHO_GRANT_ERRORS.get(str(error), f"Zoho refused the code ({error or resp.status_code})."))
        api_domain = str(body.get("api_domain") or "").rstrip("/")
        if not ZOHO_API_DOMAIN.match(api_domain):
            raise CrmError("Zoho answered with an API address this app does not recognise, so it was not used.")
        creds = {"region": region, "client_id": client_id, "client_secret": client_secret,
                 "refresh_token": body["refresh_token"]}
        conn = await _connection(db, tenant.id, "zoho") or CrmConnection(tenant_id=tenant.id, provider="zoho")
        conn.credentials_enc = encrypt_secret(json.dumps(creds))
        conn.api_base = api_domain
        conn.access_token_enc = encrypt_secret(body["access_token"])
        conn.access_expires_at = utcnow() + timedelta(seconds=int(body.get("expires_in") or 3600))
        conn.account_label = await _zoho_org_name(conn, creds, client)
    conn.connected_at, conn.last_error = utcnow(), ""
    db.add(conn)
    return conn


def _zoho_record(lead: dict[str, Any]) -> dict[str, Any]:
    first, last = _person_name(lead)
    platform = _platform(lead)
    record = {
        "First_Name": first,
        "Last_Name": (last or _record_name(lead))[:80],
        # Zoho requires a company on a lead. A post that names none says so, rather
        # than the record inventing one.
        "Company": (lead.get("companyName") or (f"Not stated (found on {platform})" if platform else "Not stated"))[:200],
        "Email": lead.get("email"),
        "Phone": lead.get("phone"),
        "Designation": lead.get("title"),
        "Website": lead.get("companyWebsite"),
        "City": (lead.get("location") or "")[:100],
        "Country": lead.get("country"),
        "Description": plain_text(integrations.lead_note(lead))[:30000],
    }
    return {k: v for k, v in record.items() if v}


async def _zoho_push(conn: CrmConnection, creds: dict[str, str], lead: dict[str, Any], note_html: str) -> str:
    record = _zoho_record(lead)
    async with _http() as client:
        for _ in range(3):
            duplicates = [f for f in ("Email", "Phone") if record.get(f)]
            payload: dict[str, Any] = {"data": [record]}
            if duplicates:
                payload["duplicate_check_fields"] = duplicates
            resp = await _zoho(conn, creds, client, "POST", "/Leads/upsert", json=payload)
            body = _body(resp)
            item = (body.get("data") or [{}])[0]
            if item.get("code") == "SUCCESS":
                break
            field = (item.get("details") or {}).get("api_name")
            if item.get("code") == "INVALID_DATA" and field in ZOHO_OPTIONAL and field in record:
                logger.info("Zoho refused the lead's %s; sending it without that field", field)
                record.pop(field)
                continue
            raise CrmError(_zoho_error(item or body, resp.status_code)
                           + (f" — field {field}" if field else ""))
        else:
            raise CrmError("Zoho CRM refused the lead's details.")
        record_id = str(item["details"]["id"])
        note = await _zoho(conn, creds, client, "POST", f"/Leads/{record_id}/Notes", json={"data": [{
            "Note_Title": "KHOJ.AI: " + (lead.get("requirementTitle") or "AI sales agent")[:100],
            "Note_Content": plain_text(note_html)[:30000],
            "Parent_Id": {"module": {"api_name": "Leads"}, "id": record_id},
        }]})
        note_item = (_body(note).get("data") or [{}])[0]
        if note_item.get("code") != "SUCCESS":
            raise CrmError(f"Zoho saved the lead ({record_id}) but refused its note: "
                           + _zoho_error(note_item or _body(note), note.status_code))
    return record_id


async def _zoho_contacts(conn: CrmConnection, creds: dict[str, str]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    async with _http() as client:
        page = 1
        while len(out) < MAX_IMPORT:
            resp = await _zoho(conn, creds, client, "GET", "/Leads",
                               params={"fields": ZOHO_IMPORT_FIELDS, "per_page": 200, "page": page})
            if resp.status_code == 204:  # Zoho's answer for "no records"
                break
            body = _body(resp)
            if resp.status_code != 200:
                raise CrmError(_zoho_error(body, resp.status_code))
            for r in body.get("data") or []:
                out.append(_contact(f"zoho:lead/{r.get('id')}", first_name=r.get("First_Name"),
                                    last_name=r.get("Last_Name"), email=r.get("Email"),
                                    phone=r.get("Phone") or r.get("Mobile"), company=r.get("Company"),
                                    title=r.get("Designation"), website=r.get("Website"),
                                    city=r.get("City"), country=r.get("Country")))
            if not (body.get("info") or {}).get("more_records"):
                break
            page += 1
    return out[:MAX_IMPORT]


# ───────────────────────────── Pipedrive ─────────────────────────────
#
# A personal API token (Settings → Personal preferences → API) sent in the
# x-api-token header to the company's own domain. People and organisations use
# API v2; notes and the current user are still v1.

PIPEDRIVE_SUBDOMAIN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def pipedrive_subdomain(value: str) -> str:
    """"acme", "acme.pipedrive.com" or "https://acme.pipedrive.com/..." -> "acme"."""
    raw = (value or "").strip().lower()
    host = urlparse(raw if "://" in raw else f"https://{raw}").hostname or ""
    sub = host.removesuffix(".pipedrive.com") if host.endswith(".pipedrive.com") else host
    if not PIPEDRIVE_SUBDOMAIN.match(sub):
        raise CrmError("Enter your Pipedrive company domain: the part before .pipedrive.com in your browser.")
    return sub


def _pd_error(resp: httpx.Response, action: str) -> CrmError:
    if resp.status_code == 401:
        return CrmError("Pipedrive rejected the API token. Copy it again from Settings → Personal preferences → API.")
    body = _body(resp)
    detail = body.get("error") or body.get("error_info") or f"HTTP {resp.status_code}"
    return CrmError(f"Pipedrive could not {action}: {detail}")


async def connect_pipedrive(db: AsyncSession, tenant: Tenant, company_domain: str, api_token: str) -> CrmConnection:
    api_token = api_token.strip()
    if not api_token:
        raise CrmError("Paste your Pipedrive API token.")
    base = f"https://{pipedrive_subdomain(company_domain)}.pipedrive.com"
    async with _http() as client:
        resp = await client.get(f"{base}/api/v1/users/me", headers={"x-api-token": api_token})
    if resp.status_code != 200:
        raise _pd_error(resp, "confirm the token")
    me = _body(resp).get("data") or {}
    # Pipedrive names its own domain; if it differs from what was typed, use its.
    real = str(me.get("company_domain") or "")
    if real and PIPEDRIVE_SUBDOMAIN.match(real):
        base = f"https://{real}.pipedrive.com"
    conn = await _connection(db, tenant.id, "pipedrive") or CrmConnection(tenant_id=tenant.id, provider="pipedrive")
    conn.credentials_enc = encrypt_secret(json.dumps({"api_token": api_token}))
    conn.api_base = base
    conn.account_label = str(me.get("company_name") or base.removeprefix("https://"))
    conn.access_token_enc, conn.access_expires_at = None, None
    conn.connected_at, conn.last_error = utcnow(), ""
    db.add(conn)
    return conn


async def _pd_find(client: httpx.AsyncClient, base: str, headers: dict[str, str], kind: str,
                   field: str, term: Optional[str]) -> Optional[int]:
    """The id of an existing person or organisation whose `field` is exactly `term`."""
    if not term or len(term) < 2:
        return None
    resp = await client.get(f"{base}/api/v2/{kind}/search", headers=headers,
                            params={"term": term, "fields": field, "exact_match": "true", "limit": 1})
    if resp.status_code != 200:
        raise _pd_error(resp, f"search {kind}")
    items = ((_body(resp).get("data") or {}).get("items")) or []
    return int(items[0]["item"]["id"]) if items else None


async def _pipedrive_push(conn: CrmConnection, creds: dict[str, str], lead: dict[str, Any], note_html: str) -> str:
    base, headers = conn.api_base, {"x-api-token": creds["api_token"]}
    company, email, phone = lead.get("companyName"), lead.get("email"), lead.get("phone")
    async with _http() as client:
        org_id = await _pd_find(client, base, headers, "organizations", "name", company)
        if company and not org_id:
            resp = await client.post(f"{base}/api/v2/organizations", headers=headers, json={"name": company[:255]})
            if resp.status_code not in (200, 201):
                raise _pd_error(resp, "create the organisation")
            org_id = int(_body(resp)["data"]["id"])
        person_id = (await _pd_find(client, base, headers, "persons", "email", email)
                     or await _pd_find(client, base, headers, "persons", "phone", phone))
        first, last = _person_name(lead)
        person: dict[str, Any] = {"name": (f"{first} {last}".strip() or _record_name(lead))[:255]}
        if email:
            person["emails"] = [{"value": email, "primary": True, "label": "work"}]
        if phone:
            person["phones"] = [{"value": phone, "primary": True, "label": "work"}]
        if org_id:
            person["org_id"] = org_id
        if person_id:
            resp = await client.patch(f"{base}/api/v2/persons/{person_id}", headers=headers, json=person)
        else:
            resp = await client.post(f"{base}/api/v2/persons", headers=headers, json=person)
        if resp.status_code not in (200, 201):
            raise _pd_error(resp, "save the person")
        person_id = int(_body(resp)["data"]["id"])
        note: dict[str, Any] = {"content": note_html, "person_id": person_id}
        if org_id:
            note["org_id"] = org_id
        resp = await client.post(f"{base}/api/v1/notes", headers=headers, json=note)
        if resp.status_code not in (200, 201):
            raise CrmError(f"Pipedrive saved the person ({person_id}) but refused the note: "
                           + str(_pd_error(resp, "add the note")))
    return str(person_id)


async def _pipedrive_contacts(conn: CrmConnection, creds: dict[str, str]) -> list[dict[str, Any]]:
    base, headers = conn.api_base, {"x-api-token": creds["api_token"]}
    people: list[dict[str, Any]] = []
    async with _http() as client:
        cursor: Optional[str] = None
        while len(people) < MAX_IMPORT:
            params: dict[str, Any] = {"limit": 100}
            if cursor:
                params["cursor"] = cursor
            resp = await client.get(f"{base}/api/v2/persons", headers=headers, params=params)
            if resp.status_code != 200:
                raise _pd_error(resp, "list people")
            body = _body(resp)
            people.extend(body.get("data") or [])
            cursor = (body.get("additional_data") or {}).get("next_cursor")
            if not cursor:
                break
        # People carry an organisation id only; one request names them all.
        org_ids = sorted({p["org_id"] for p in people if p.get("org_id")})[:100]
        orgs: dict[int, str] = {}
        if org_ids:
            resp = await client.get(f"{base}/api/v2/organizations", headers=headers,
                                    params={"ids": ",".join(map(str, org_ids)), "limit": 100})
            if resp.status_code == 200:
                orgs = {o["id"]: o.get("name") for o in _body(resp).get("data") or []}

    def primary(values: Any) -> Optional[str]:
        values = values or []
        chosen = next((v for v in values if v.get("primary")), values[0] if values else None)
        return chosen.get("value") if chosen else None

    return [_contact(f"pipedrive:person/{p.get('id')}", first_name=p.get("first_name"), last_name=p.get("last_name")
                     or (None if p.get("first_name") else p.get("name")), email=primary(p.get("emails")),
                     phone=primary(p.get("phones")), company=orgs.get(p.get("org_id")))
            for p in people[:MAX_IMPORT]]


# ───────────────────────────── One interface for all three ─────────────────────────────

async def _connection(db: AsyncSession, tenant_id: str, provider: str) -> Optional[CrmConnection]:
    return (await db.execute(select(CrmConnection).where(
        CrmConnection.tenant_id == tenant_id, CrmConnection.provider == provider))).scalar_one_or_none()


def _require(provider: str) -> None:
    if provider not in PROVIDERS:
        raise CrmError(f"Unknown CRM '{provider}'.")


async def _stored(db: AsyncSession, tenant: Tenant, provider: str) -> tuple[CrmConnection, dict[str, str]]:
    conn = await _connection(db, tenant.id, provider)
    if not conn:
        raise NotConnected(f"Connect {PROVIDERS[provider]} first (Settings → CRM & integrations).")
    return conn, json.loads(decrypt_secret(conn.credentials_enc) or "{}")


async def connected(db: AsyncSession, tenant: Tenant) -> list[str]:
    """The CRMs this workspace has connected, HubSpot first."""
    stored = set((await db.execute(select(CrmConnection.provider).where(
        CrmConnection.tenant_id == tenant.id))).scalars().all())
    return [p for p in PROVIDERS if (p == "hubspot" and tenant.hubspot_token_enc) or p in stored]


async def stored_connected(db: AsyncSession, tenant: Tenant) -> list[str]:
    """The connected CRMs whose deliveries are queued by provider name (all but HubSpot)."""
    return [p for p in await connected(db, tenant) if p in STORED]


async def disconnect(db: AsyncSession, tenant: Tenant, provider: str) -> None:
    _require(provider)
    if provider == "hubspot":
        tenant.hubspot_token_enc = None
        return
    conn = await _connection(db, tenant.id, provider)
    if conn:
        await db.delete(conn)


async def list_contacts(db: AsyncSession, tenant: Tenant, provider: str) -> list[dict[str, Any]]:
    """Every contact the CRM will give us (up to MAX_IMPORT), in the importer's shape."""
    _require(provider)
    if provider == "hubspot":
        if not tenant.hubspot_token_enc:
            raise NotConnected("Connect HubSpot first.")
        try:
            rows = await integrations.hubspot_list_contacts(decrypt_secret(tenant.hubspot_token_enc), MAX_IMPORT)
        except integrations.HubSpotError as e:
            raise CrmError(str(e)) from e
        except httpx.HTTPError as e:
            raise CrmError(f"HubSpot did not answer ({type(e).__name__}).") from e
        return [_contact(f"hubspot:contact/{c.get('hs_id')}", first_name=c.get("firstname"),
                         last_name=c.get("lastname"), email=c.get("email"),
                         phone=c.get("phone") or c.get("mobilephone"), company=c.get("company"),
                         title=c.get("jobtitle"), website=c.get("website"), city=c.get("city"),
                         country=c.get("country")) for c in rows]
    conn, creds = await _stored(db, tenant, provider)
    try:
        contacts = await (_zoho_contacts if provider == "zoho" else _pipedrive_contacts)(conn, creds)
    except CrmError as e:
        conn.last_error = str(e)[:300]
        raise
    except httpx.HTTPError as e:
        conn.last_error = f"{PROVIDERS[provider]} did not answer ({type(e).__name__})."
        raise CrmError(conn.last_error) from e
    conn.last_sync_at, conn.last_error = utcnow(), ""
    return contacts


async def push(db: AsyncSession, tenant: Tenant, provider: str, lead: dict[str, Any], note_html: str) -> str:
    """Create or update the lead in the CRM and attach the note. Returns the CRM's record id."""
    _require(provider)
    if provider == "hubspot":
        if not tenant.hubspot_token_enc:
            raise NotConnected("Connect HubSpot first.")
        try:
            return await integrations.hubspot_push(decrypt_secret(tenant.hubspot_token_enc), lead, note_html)
        except integrations.HubSpotError as e:
            raise CrmError(str(e)) from e
        except httpx.HTTPError as e:
            raise CrmError(f"HubSpot did not answer ({type(e).__name__}).") from e
    conn, creds = await _stored(db, tenant, provider)
    try:
        record_id = await (_zoho_push if provider == "zoho" else _pipedrive_push)(conn, creds, lead, note_html)
    except CrmError as e:
        conn.last_error = str(e)[:300]
        raise
    except httpx.HTTPError as e:
        conn.last_error = f"{PROVIDERS[provider]} did not answer ({type(e).__name__})."
        raise CrmError(conn.last_error) from e
    conn.last_sync_at, conn.last_error = utcnow(), ""
    return record_id


async def status(db: AsyncSession, tenant: Tenant) -> list[dict[str, Any]]:
    """One card per CRM for the Settings screen."""
    rows = {c.provider: c for c in (await db.execute(select(CrmConnection).where(
        CrmConnection.tenant_id == tenant.id))).scalars().all()}
    cards = []
    for provider, name in PROVIDERS.items():
        conn = rows.get(provider)
        cards.append({
            "id": provider,
            "name": name,
            "connected": bool(tenant.hubspot_token_enc) if provider == "hubspot" else conn is not None,
            "account": conn.account_label if conn else None,
            "connectedAt": conn.connected_at.isoformat() if conn else None,
            "lastSyncAt": conn.last_sync_at.isoformat() if conn and conn.last_sync_at else None,
            "lastError": conn.last_error if conn else "",
        })
    return cards
