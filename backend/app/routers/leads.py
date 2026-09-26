"""
Leads router — lead management, own-list import (CSV/Excel), export, AI
rescoring, approach generation and public-website enrichment.
"""

import csv
import io
import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import StreamingResponse
from openpyxl import Workbook, load_workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from pydantic import BaseModel
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, record_usage
from app.core.entitlements import ensure_active, remaining_lead_quota
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import call_out, lead_out
from app.db import get_db
from app.models.db_models import (BookingInvite, BusinessProfile, Call, ContactPlan, DiscoveredContact, DoNotCall,
                                  EnrichmentJob, Lead, SmsMessage, utcnow)
from app.services.connectors import RawPost
from app.services.discovery import qualify_posts
from app.services.gemini_service import ensure_str_list, gemini_service, split_runaway_list
from app.services.languages import resolve_language
from app.services.targeting import places_for
from app.services import enrichment, followup, market_intel
from app.services.persona import OPPORTUNITY_PATTERNS, OPPORTUNITY_TYPES, approach_context
from app.services.phones import excel_rounded, normalize_phone, phone_digits
from app.services.safe_fetch import registrable_domain
from app.services.scoring import clamp, fit_label, freshness_score, weighted_total
from app.services.timezones import resolve_timezone
from app.services.website_finder import clean_website

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/leads", tags=["Leads"])

LEAD_STATUSES = {"new", "reviewed", "in_campaign", "contacted", "callback", "interested", "not_interested",
                 "handed_off", "do_not_call"}
IMPORT_FIELDS = {
    "prospect_name": ["name", "full name", "contact", "contact name", "prospect", "prospect name", "person"],
    # CRM exports usually split the name in two. They are mapped separately and joined,
    # because the column picker lets each field be chosen once.
    "first_name": ["first name", "firstname", "given name", "forename", "first"],
    "last_name": ["last name", "lastname", "surname", "family name", "last"],
    "title": ["title", "job title", "designation", "role", "position"],
    "company_name": ["company", "company name", "organization", "organisation", "account", "business"],
    "company_website": ["website", "company website", "url", "domain", "site"],
    "email": ["email", "e-mail", "email address", "mail"],
    "phone": ["phone", "phone number", "mobile", "mobile number", "telephone", "contact number", "number", "cell"],
    "location": ["location", "city", "address", "region", "state"],
    "country": ["country"],
    "timezone": ["timezone", "time zone", "tz"],
    "company_industry": ["industry", "sector", "vertical"],
    "preferred_language": ["language", "preferred language", "lang"],
    "requirement_text": ["requirement", "requirement text", "need", "description", "requirement snippet"],
    "source_url": ["source url", "source", "post url", "link"],
    "notes": ["notes", "note", "comments", "remarks"],
}
MAX_IMPORT_ROWS = 5000
# The two halves of a name are joined into prospect_name rather than stored themselves.
NAME_PARTS = ("first_name", "last_name")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EXCEL_ROUNDED_REASON = ("Phone '{value}' was cut short by Excel. Format the Phone column as Text, "
                        "re-enter the numbers and save again")


async def _get_lead(db: AsyncSession, current: CurrentUser, lead_id: str) -> Lead:
    lead = await db.get(Lead, lead_id)
    if not lead or lead.tenant_id != current.tenant_id:
        raise HTTPException(404, "Lead not found")
    return lead


def _apply_filters(stmt, tenant_id: str, q, status, origin, min_fit, source, hot, has_phone, run_id, opp_type=None,
                   location=None, industry=None, within_days=None):
    conds = [Lead.tenant_id == tenant_id]
    if location:
        # The same place knowledge discovery uses, so "Gujarat" finds a lead in Surat.
        places = places_for(location)
        conds.append(or_(*(or_(func.lower(func.coalesce(Lead.location, "")).like(f"%{p}%"),
                               func.lower(func.coalesce(Lead.country, "")).like(f"%{p}%")) for p in places)))
    if industry:
        conds.append(func.lower(func.coalesce(Lead.company_industry, "")).like(f"%{industry.lower().strip()}%"))
    if within_days:
        conds.append(Lead.source_posted_at >= utcnow() - timedelta(days=int(within_days)))
    if q:
        like = f"%{q.lower()}%"
        conds.append(or_(
            func.lower(func.coalesce(Lead.prospect_name, "")).like(like),
            func.lower(func.coalesce(Lead.company_name, "")).like(like),
            func.lower(func.coalesce(Lead.requirement_title, "")).like(like),
            func.lower(Lead.requirement_text).like(like),
            func.lower(func.coalesce(Lead.email, "")).like(like),
        ))
    if status:
        conds.append(Lead.status.in_(status.split(",")))
    if origin:
        conds.append(Lead.origin == origin)
    if min_fit:
        conds.append(Lead.fit_total >= min_fit)
    if source:
        conds.append(Lead.source_platform.like(f"%{source}%"))
    if hot:
        conds.append(Lead.is_hot.is_(True))
    if has_phone:
        conds.append(and_(Lead.phone.is_not(None), Lead.phone != ""))
    if run_id:
        conds.append(Lead.discovery_run_id == run_id)
    if opp_type in OPPORTUNITY_TYPES:
        platform = func.lower(Lead.source_platform)
        conds.append(Lead.origin == "discovered")
        if opp_type == "post":
            conds.extend(~platform.like(f"%{needle}%") for needle in OPPORTUNITY_PATTERNS.values())
        else:
            conds.append(platform.like(f"%{OPPORTUNITY_PATTERNS[opp_type]}%"))
    return stmt.where(*conds)


SORTS = {
    "fit": Lead.fit_total.desc(),
    "newest": Lead.created_at.desc(),
    "interest": Lead.interest_score.desc(),
    "posted": Lead.source_posted_at.desc(),
}


@router.get("")
async def list_leads(
    q: Optional[str] = None,
    status: Optional[str] = None,
    origin: Optional[str] = None,
    minFit: int = 0,
    source: Optional[str] = None,
    hot: bool = False,
    hasPhone: bool = False,
    runId: Optional[str] = None,
    oppType: Optional[str] = None,
    location: Optional[str] = None,
    industry: Optional[str] = None,
    withinDays: Optional[int] = Query(None, ge=1, le=365),
    sort: str = "fit",
    page: int = Query(1, ge=1),
    pageSize: int = Query(50, ge=1, le=200),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    base = _apply_filters(select(Lead), current.tenant_id, q, status, origin, minFit, source, hot, hasPhone, runId,
                          oppType, location, industry, withinDays)
    total = (await db.execute(_apply_filters(select(func.count(Lead.id)), current.tenant_id, q, status, origin,
                                             minFit, source, hot, hasPhone, runId, oppType,
                                             location, industry, withinDays))).scalar_one()
    rows = (await db.execute(base.order_by(SORTS.get(sort, SORTS["fit"]), Lead.created_at.desc())
                             .offset((page - 1) * pageSize).limit(pageSize))).scalars().all()
    platforms = (await db.execute(select(Lead.source_platform).where(Lead.tenant_id == current.tenant_id)
                                  .distinct())).scalars().all()
    # Contact discovery state for the leads on this page, in one query.
    jobs = dict((await db.execute(select(EnrichmentJob.lead_id, EnrichmentJob.status).where(
        EnrichmentJob.tenant_id == current.tenant_id, EnrichmentJob.lead_id.in_([l.id for l in rows])))).all()) if rows else {}
    return {"items": [{**lead_out(l), "enrichmentStatus": jobs.get(l.id)} for l in rows], "total": total, "page": page,
            "pageSize": pageSize, "platforms": sorted(p for p in platforms if p)}


class SmartSearch(BaseModel):
    query: str


def _clean_search_filters(raw: dict[str, Any]) -> dict[str, Any]:
    """Keep only filters the lead list understands, with values it accepts.

    The model's job is to translate a sentence into these, not to invent new ones,
    so anything unknown or out of range is dropped rather than trusted.
    """
    out: dict[str, Any] = {}
    for key in ("q", "location", "industry"):
        value = raw.get(key)
        if isinstance(value, str) and value.strip():
            out[key] = value.strip()[:100]
    for key, lo, hi in (("withinDays", 1, 365), ("minFit", 1, 100)):
        value = raw.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and lo <= value <= hi:
            out[key] = int(value)
    for key in ("hot", "hasPhone"):
        if raw.get(key) is True:
            out[key] = True
    if raw.get("status") in LEAD_STATUSES:
        out["status"] = raw["status"]
    if raw.get("oppType") in OPPORTUNITY_TYPES:
        out["oppType"] = raw["oppType"]
    if raw.get("sort") in SORTS:
        out["sort"] = raw["sort"]
    return out


@router.post("/smart-search")
async def smart_search(body: SmartSearch, current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    """A plain-language request, in any language, turned into the lead list's filters."""
    query = body.query.strip()[:500]
    if not query:
        raise HTTPException(400, "Type what you are looking for.")
    if not gemini_service.is_configured():
        return {"filters": {"q": query}, "usedAI": False}
    try:
        prompt = gemini_service.load_prompt("smart_search_prompt.txt").format(
            query=query, today=utcnow().strftime("%A %d %B %Y"))
        filters = _clean_search_filters(await gemini_service.generate_object(prompt) or {})
    except Exception:
        logger.exception("Smart search could not be interpreted")
        return {"filters": {"q": query}, "usedAI": False}
    record_usage(db, current.tenant_id, "ai_request", 1)
    await db.commit()
    return {"filters": filters or {"q": query}, "usedAI": bool(filters)}


@router.get("/export.{format}")
async def export_leads(
    format: Literal["csv", "xlsx"],
    q: Optional[str] = None,
    status: Optional[str] = None,
    origin: Optional[str] = None,
    minFit: int = 0,
    source: Optional[str] = None,
    hot: bool = False,
    hasPhone: bool = False,
    runId: Optional[str] = None,
    sort: str = "fit",
    oppType: Optional[str] = None,
    location: Optional[str] = None,
    industry: Optional[str] = None,
    withinDays: Optional[int] = Query(None, ge=1, le=365),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(_apply_filters(select(Lead), current.tenant_id, q, status, origin, minFit, source, hot,
                                            hasPhone, runId, oppType, location, industry, withinDays).order_by(SORTS.get(sort, SORTS["fit"]), Lead.created_at.desc()))).scalars().all()
    header = ["id", "status", "fit_total", "fit_label", "interest_score", "hot", "prospect_name", "title", "company_name",
              "company_website", "company_industry", "company_size", "email", "phone", "linkedin_url", "location",
              "country", "timezone", "source_platform", "source_url", "source_posted_at", "requirement_title",
              "evidence", "field_sources", "origin", "created_at"]
    values = [header]
    for l in rows:
        values.append([
            l.id, l.status, l.fit_total, l.fit_label, l.interest_score, l.is_hot, l.prospect_name, l.title,
            l.company_name, l.company_website, l.company_industry, l.company_size, l.email, l.phone, l.linkedin_url,
            l.location, l.country, l.timezone, l.source_platform,
            l.source_url, l.source_posted_at.isoformat() if l.source_posted_at else "", l.requirement_title,
            " | ".join(l.evidence_snippets or []), json.dumps(l.field_sources or {}), l.origin, l.created_at.isoformat(),
        ])
    if format == "xlsx":
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Leads"
        for row_index, row in enumerate(values, start=1):
            for column_index, value in enumerate(row, start=1):
                cell = sheet.cell(row_index, column_index, ILLEGAL_CHARACTERS_RE.sub("", value) if isinstance(value, str) else value)
                if isinstance(value, str):
                    cell.data_type = "s"  # Source text must never become an Excel formula.
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        buf = io.BytesIO()
        workbook.save(buf)
        content, media = buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        buf = io.StringIO()
        writer = csv.writer(buf)
        for row in values:
            writer.writerow(["'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v for v in row])
        content, media = buf.getvalue(), "text/csv"
    audit(db, "leads.exported", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          detail={"count": len(rows), "format": format})
    await db.commit()
    filename = f"leads-{datetime.now().strftime('%Y%m%d-%H%M')}.{format}"
    return StreamingResponse(iter([content]), media_type=media,
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ───────────────────────────── Import ─────────────────────────────

def _decode_text(data: bytes) -> str:
    """The text of an uploaded CSV, in whichever encoding the spreadsheet saved it.

    Excel's "Unicode Text" is UTF-16 with a byte-order mark; its plain "CSV" on
    Windows is the ANSI code page, whose accented names are not valid UTF-8.
    """
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _read_table(filename: str, data: bytes) -> tuple[list[str], list[list[str]], int]:
    """Headers, the rows that will be imported, and how many data rows the file held.

    The third value lets the caller say how many rows were left behind, rather than
    dropping everything past the limit without a word.
    """
    name = (filename or "").lower()
    if name.endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        ws = wb.worksheets[0]
        rows = [["" if c is None else str(c).strip() for c in r] for r in ws.iter_rows(values_only=True)]
    elif name.endswith((".csv", ".txt")):
        text = _decode_text(data)
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t") if text.strip() else csv.excel
        except csv.Error:
            # One column has no delimiter to find — a bare list of phone numbers is the
            # likeliest file anyone uploads, and it must not fail the whole upload.
            dialect = csv.excel
        # newline="" leaves line endings to the csv reader, which knows all three:
        # a file saved by Excel on a Mac ends its lines with a bare "\r".
        rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text, newline=""), dialect)]
    else:
        raise HTTPException(400, "Upload a .csv or .xlsx file.")
    rows = [r for r in rows if any(c for c in r)]
    if not rows:
        raise HTTPException(400, "The file is empty.")
    body = rows[1:]
    return rows[0], body[:MAX_IMPORT_ROWS], len(body)


def _suggest_mapping(headers: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for h in headers:
        # Underscores become spaces so this file's own export headers (prospect_name,
        # company_website) match the same names the synonyms are written in.
        key = h.strip().lower().replace("_", " ")
        for field, synonyms in IMPORT_FIELDS.items():
            if field not in mapping.values() and (key == field.replace("_", " ") or key in synonyms):
                mapping[h] = field
                break
    return mapping


@router.post("/import/preview")
async def import_preview(file: UploadFile = File(...), current: CurrentUser = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    headers, rows, total = _read_table(file.filename or "", await file.read())
    mapping = _suggest_mapping(headers)
    # A phone column Excel rounded (9.19877E+11) cannot be imported, and the user
    # can only fix it in the spreadsheet, so they hear about it before uploading.
    phone_col = next((headers.index(col) for col, field in mapping.items() if field == "phone"), None)
    rounded = sum(1 for r in rows if phone_col is not None and phone_col < len(r) and excel_rounded(r[phone_col]))
    # Rows repeating an earlier row's phone (or, without one, email). Several means a
    # list that shares one number on purpose, and the screen offers to keep them all.
    email_col = next((headers.index(col) for col, field in mapping.items() if field == "email"), None)
    seen: set[str] = set()
    shared = 0
    for r in rows:
        phone = phone_digits(r[phone_col]) if phone_col is not None and phone_col < len(r) else ""
        email = r[email_col].lower() if email_col is not None and email_col < len(r) else ""
        contact = f"p:{phone}" if phone else f"e:{email}" if email else ""
        if contact:
            shared += contact in seen
            seen.add(contact)
    # Imported leads count toward the monthly lead limit, as discovered ones do. Said
    # here, before the upload, so a file larger than what is left is not a surprise.
    return {"headers": headers, "sampleRows": rows[:5], "totalRows": total, "importableRows": len(rows),
            "skippedBeyondLimit": max(0, total - len(rows)), "rowLimit": MAX_IMPORT_ROWS,
            "quotaRemaining": await remaining_lead_quota(db, current.tenant), "leadQuota": current.tenant.lead_quota,
            "excelRoundedPhones": rounded, "sharedContactRows": shared,
            "suggestedMapping": mapping, "fields": list(IMPORT_FIELDS.keys())}


@router.post("/import")
async def import_leads(
    request: Request,
    file: UploadFile = File(...),
    mapping: str = Form("{}"),
    defaultCountryCode: str = Form(""),
    allowSharedContacts: bool = Form(False),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ensure_active(current.tenant)
    headers, rows, total = _read_table(file.filename or "", await file.read())
    try:
        col_map: dict[str, str] = json.loads(mapping) or _suggest_mapping(headers)
    except json.JSONDecodeError:
        raise HTTPException(400, "Invalid column mapping")
    index_of = {field: headers.index(col) for col, field in col_map.items() if col in headers and field in IMPORT_FIELDS}
    if "phone" not in index_of and "email" not in index_of:
        raise HTTPException(400, "Map at least a Phone or Email column.")

    existing_keys = set((await db.execute(select(Lead.dedupe_key).where(Lead.tenant_id == current.tenant_id))).scalars().all())
    if allowSharedContacts:
        # Leads already here under a plain contact key are matched by contact and
        # company too, or a file imported once without this option would bring its
        # first company in a second time.
        for dk, company, name in (await db.execute(select(Lead.dedupe_key, Lead.company_name, Lead.prospect_name)
                                                   .where(Lead.tenant_id == current.tenant_id))).all():
            who = (company or name or "").strip().lower()
            if who and "|" not in dk:
                existing_keys.add(f"{dk}|{who}"[:300])
    quota = await remaining_lead_quota(db, current.tenant)
    created, invalid = 0, []
    imported: list[Lead] = []
    # Every row not imported is listed with its reason, so none goes missing unexplained.
    duplicate_rows: list[dict[str, Any]] = []
    over_limit_rows: list[int] = []
    row_of_key: dict[str, int] = {}

    for row_no, row in enumerate(rows, start=2):
        def cell(field: str) -> str:
            i = index_of.get(field)
            return row[i].strip() if i is not None and i < len(row) and row[i] else ""

        phone = normalize_phone(cell("phone"), defaultCountryCode) if cell("phone") else None
        email = cell("email").lower() or None
        if cell("phone") and not phone:
            reason = (EXCEL_ROUNDED_REASON.format(value=cell("phone")) if excel_rounded(cell("phone"))
                      else f"Invalid phone number '{cell('phone')}'")
            invalid.append({"row": row_no, "reason": reason})
            continue
        if email and not EMAIL_RE.match(email):
            invalid.append({"row": row_no, "reason": f"Invalid email '{cell('email')}'"})
            continue
        if not phone and not email:
            invalid.append({"row": row_no, "reason": "Missing phone and email"})
            continue
        key = f"phone:{phone_digits(phone)}" if phone else f"email:{email}"
        contact = phone or email
        if allowSharedContacts:
            # One phone for several leads: a switchboard, or a demo list that must all
            # ring the single number a trial telephony account may call. Each company
            # (or person) is still one lead, so the same file imported twice is not.
            who = (cell("company_name") or cell("prospect_name")
                   or f"{cell('first_name')} {cell('last_name')}").strip().lower()
            if who:
                key = f"{key}|{who}"[:300]
        if key in row_of_key:
            same = "contact and company" if allowSharedContacts else "contact"
            duplicate_rows.append({"row": row_no, "reason": f"Same {same} as row {row_of_key[key]} ({contact})"})
            continue
        if key in existing_keys:
            duplicate_rows.append({"row": row_no, "reason": f"Already in your leads ({contact})"})
            continue
        if created >= quota:
            over_limit_rows.append(row_no)
            continue
        row_of_key[key] = row_no
        values = {f: cell(f) or None for f in IMPORT_FIELDS if f not in ("phone", "email")}
        name = values.get("prospect_name") or " ".join(
            part for part in (values.get("first_name"), values.get("last_name")) if part) or None
        sources = {f: "customer_import" for f in IMPORT_FIELDS if f not in NAME_PARTS and cell(f)}
        if name:
            sources["prospect_name"] = "customer_import"
        tz = resolve_timezone(values.get("timezone"), values.get("country"), values.get("location"), phone)
        lead = Lead(
            tenant_id=current.tenant_id,
            origin="imported",
            dedupe_key=key,
            prospect_name=name,
            title=values.get("title"),
            company_name=values.get("company_name"),
            company_website=values.get("company_website"),
            email=email,
            phone=phone,
            location=values.get("location"),
            country=values.get("country"),
            timezone=tz,
            company_industry=values.get("company_industry"),
            preferred_language=((values.get("preferred_language") or "")[:10] or
                                resolve_language(values.get("country"), values.get("location"), phone)),
            requirement_text=values.get("requirement_text") or "",
            source_platform=f"Customer import ({file.filename})",
            source_url=values.get("source_url"),
            notes=values.get("notes") or "",
            field_sources=sources,
            data_confidence="high",
        )
        db.add(lead)
        imported.append(lead)
        created += 1
    if created:
        record_usage(db, current.tenant_id, "lead_created", created)
        await db.flush()
    # A row with only a phone or only an email is looked up on its company's website.
    queued = enrichment.enqueue_new_leads(db, current.tenant_id, imported)
    audit(db, "leads.imported", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          detail={"file": file.filename, "created": created, "duplicates": len(duplicate_rows),
                  "invalid": len(invalid), "overLeadLimit": len(over_limit_rows), "contactDiscoveryQueued": queued},
          ip=client_ip(request))
    await db.commit()
    if queued:
        enrichment.run_soon()
    return {"totalRows": total, "created": created, "duplicates": len(duplicate_rows), "contactDiscoveryQueued": queued,
            "duplicateRows": duplicate_rows[:100], "invalid": invalid[:100], "invalidCount": len(invalid),
            "overLeadLimit": len(over_limit_rows), "overLeadLimitRows": over_limit_rows[:100],
            "leadQuota": current.tenant.lead_quota,
            "skippedBeyondLimit": max(0, total - len(rows)), "rowLimit": MAX_IMPORT_ROWS}


# ───────────────────────────── Single lead ─────────────────────────────

class LeadCreate(BaseModel):
    prospectName: Optional[str] = None
    title: Optional[str] = None
    companyName: Optional[str] = None
    companyWebsite: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    country: Optional[str] = None
    timezone: Optional[str] = None
    requirementText: Optional[str] = None
    notes: Optional[str] = None
    defaultCountryCode: Optional[str] = ""


class LeadUpdate(LeadCreate):
    status: Optional[str] = None
    assignedUserId: Optional[str] = None
    preferredLanguage: Optional[str] = None


FIELD_MAP = {
    "prospectName": "prospect_name", "title": "title", "companyName": "company_name", "companyWebsite": "company_website",
    "email": "email", "phone": "phone", "location": "location", "country": "country", "timezone": "timezone",
    "requirementText": "requirement_text", "notes": "notes", "assignedUserId": "assigned_user_id",
    "preferredLanguage": "preferred_language",
}


@router.post("")
async def create_lead(body: LeadCreate, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ensure_active(current.tenant)
    phone = normalize_phone(body.phone, body.defaultCountryCode or "") if body.phone and body.phone.strip() else None
    if body.phone and body.phone.strip() and not phone:
        raise HTTPException(400, "Invalid phone number")
    email = (body.email or "").strip().lower() or None
    if email and not EMAIL_RE.match(email):
        raise HTTPException(400, "Invalid email address")
    company = (body.companyName or "").strip()
    website = None
    if body.companyWebsite and body.companyWebsite.strip():
        try:
            website = clean_website(body.companyWebsite)
        except ValueError as exc:
            raise HTTPException(400, str(exc))
    # A company name and website are enough: contact discovery looks for the
    # email and phone on that website (the same rule as the Add lead form).
    if not phone and not email and not (company and website):
        raise HTTPException(400, "Provide a phone number or email, or a company name and website.")
    if phone:
        key = f"phone:{phone_digits(phone)}"
    elif email:
        key = f"email:{email}"
    else:
        key = f"site:{registrable_domain(website)}|{(body.prospectName or '').strip().lower()}"[:300]
    if (await db.execute(select(Lead.id).where(Lead.tenant_id == current.tenant_id, Lead.dedupe_key == key))).first():
        raise HTTPException(409, "A lead with this phone, email or company website already exists")
    lead = Lead(tenant_id=current.tenant_id, origin="manual", dedupe_key=key, source_platform="Added manually",
                data_confidence="high")
    for field, column in FIELD_MAP.items():
        value = getattr(body, field, None)
        if value is not None and column != "assigned_user_id":
            setattr(lead, column, value.strip() if isinstance(value, str) else value)
            if getattr(lead, column) == "":
                setattr(lead, column, None if column not in ("notes", "requirement_text") else "")
    lead.company_website = website
    lead.phone = phone
    lead.email = email
    lead.timezone = resolve_timezone(body.timezone, body.country, body.location, phone)
    lead.field_sources = {k: "user" for k in FIELD_MAP.values() if getattr(lead, k, None)}
    db.add(lead)
    await db.flush()
    record_usage(db, current.tenant_id, "lead_created", 1, lead.id)
    queued = enrichment.enqueue_new_leads(db, current.tenant_id, [lead])
    await db.commit()
    if queued:
        enrichment.run_soon()
    return lead_out(lead)


@router.get("/{lead_id}")
async def get_lead(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    lead = await _get_lead(db, current, lead_id)
    calls = (await db.execute(select(Call).where(Call.lead_id == lead.id).order_by(Call.created_at.desc()))).scalars().all()
    return {**lead_out(lead), "calls": [call_out(c, include_transcript=False) for c in calls]}


@router.get("/{lead_id}/followup")
async def get_followup(lead_id: str, current: CurrentUser = Depends(get_current_user),
                       db: AsyncSession = Depends(get_db)):
    """Latest outcome, next attempt, retry reason and email/SMS status for a lead."""
    lead = await _get_lead(db, current, lead_id)
    return await followup.view(db, lead)


@router.post("/{lead_id}/followup/cancel")
async def cancel_followup(lead_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Stop the pending automatic call or booked callback for this lead."""
    lead = await _get_lead(db, current, lead_id)
    await followup.cancel(db, lead, actor=current.user.email)
    audit(db, "lead.followup_cancelled", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id, ip=client_ip(request))
    await db.commit()
    return await followup.view(db, lead)


class FollowupReschedule(BaseModel):
    # "2026-09-26T16:30" is read as India time; an ISO time with an offset is taken as given.
    at: str


@router.post("/{lead_id}/followup/reschedule")
async def reschedule_followup(lead_id: str, body: FollowupReschedule, request: Request,
                              current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Book the next call for a time a person chose, replacing any automatic retry."""
    lead = await _get_lead(db, current, lead_id)
    at = followup.parse_local(body.at)
    if not at:
        raise HTTPException(400, "Send the time as YYYY-MM-DDTHH:MM.")
    try:
        await followup.reschedule(db, lead, at, actor=current.user.email)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    audit(db, "lead.followup_rescheduled", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="lead", target_id=lead.id,
          detail={"at": at.isoformat()}, ip=client_ip(request))
    await db.commit()
    return await followup.view(db, lead)


@router.patch("/{lead_id}")
async def update_lead(lead_id: str, body: LeadUpdate, request: Request,
                      current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    lead = await _get_lead(db, current, lead_id)
    sources = dict(lead.field_sources or {})
    for field, column in FIELD_MAP.items():
        value = getattr(body, field, None)
        if value is None:
            continue
        if column == "phone":
            value = normalize_phone(value, body.defaultCountryCode or "") if value else None
            if body.phone and not value:
                raise HTTPException(400, "Invalid phone number")
        setattr(lead, column, value or None if column not in ("notes", "requirement_text") else value)
        sources[column] = "user"
    if body.status:
        if body.status not in LEAD_STATUSES:
            raise HTTPException(400, f"Invalid status. Use one of: {', '.join(sorted(LEAD_STATUSES))}")
        lead.status = body.status
        if body.status == "do_not_call" and lead.phone:
            exists = (await db.execute(select(DoNotCall.id).where(DoNotCall.tenant_id == current.tenant_id,
                                                                  DoNotCall.phone == lead.phone))).first()
            if not exists:
                db.add(DoNotCall(tenant_id=current.tenant_id, phone=lead.phone, reason="Marked by user"))
    if body.phone is not None or body.country is not None or body.location is not None:
        lead.timezone = resolve_timezone(lead.timezone, lead.country, lead.location, lead.phone)
    lead.field_sources = sources
    audit(db, "lead.updated", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="lead", target_id=lead.id, detail={"fields": [k for k, v in body.model_dump().items() if v is not None]},
          ip=client_ip(request))
    await db.commit()
    return lead_out(lead)


async def _delete_booking_links(db: AsyncSession, tenant_id: str, lead_id: str) -> None:
    """A deleted lead takes its booking links and texts with it (SQLite does not cascade)."""
    await db.execute(delete(SmsMessage).where(SmsMessage.tenant_id == tenant_id, SmsMessage.lead_id == lead_id))
    await db.execute(delete(ContactPlan).where(ContactPlan.tenant_id == tenant_id, ContactPlan.lead_id == lead_id))
    await db.execute(delete(BookingInvite).where(BookingInvite.tenant_id == tenant_id, BookingInvite.lead_id == lead_id))


@router.delete("/{lead_id}", status_code=204)
async def delete_lead(lead_id: str, request: Request, current: CurrentUser = Depends(get_current_user),
                      db: AsyncSession = Depends(get_db)):
    lead = await _get_lead(db, current, lead_id)
    await db.execute(delete(EnrichmentJob).where(EnrichmentJob.tenant_id == current.tenant_id, EnrichmentJob.lead_id == lead.id))
    await db.execute(delete(DiscoveredContact).where(DiscoveredContact.tenant_id == current.tenant_id,
                                                     DiscoveredContact.lead_id == lead.id))
    await _delete_booking_links(db, current.tenant_id, lead.id)
    await db.delete(lead)
    audit(db, "lead.deleted", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          target_type="lead", target_id=lead_id, ip=client_ip(request))
    await db.commit()


class BulkAction(BaseModel):
    ids: list[str]
    status: Optional[str] = None
    delete: bool = False


@router.post("/bulk")
async def bulk_action(body: BulkAction, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Lead).where(Lead.tenant_id == current.tenant_id, Lead.id.in_(body.ids)))).scalars().all()
    if body.status and body.status not in LEAD_STATUSES:
        raise HTTPException(400, "Invalid status")
    for lead in rows:
        if body.delete:
            await db.execute(delete(EnrichmentJob).where(EnrichmentJob.tenant_id == current.tenant_id, EnrichmentJob.lead_id == lead.id))
            await db.execute(delete(DiscoveredContact).where(DiscoveredContact.tenant_id == current.tenant_id,
                                                             DiscoveredContact.lead_id == lead.id))
            await _delete_booking_links(db, current.tenant_id, lead.id)
            await db.delete(lead)
        elif body.status:
            lead.status = body.status
    audit(db, "leads.bulk", tenant_id=current.tenant_id, actor_user_id=current.id, actor_email=current.user.email,
          detail={"count": len(rows), "status": body.status, "delete": body.delete})
    await db.commit()
    return {"updated": len(rows)}


# ───────────────────────────── AI actions ─────────────────────────────

async def _profile(db: AsyncSession, tenant_id: str) -> BusinessProfile:
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id))).scalar_one_or_none()
    if not profile or not profile.analyzed_at:
        raise HTTPException(409, "Complete business onboarding first.")
    return profile


@router.post("/{lead_id}/rescore")
async def rescore(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured.")
    lead = await _get_lead(db, current, lead_id)
    profile = await _profile(db, current.tenant_id)
    if not (lead.requirement_text or lead.requirement_title):
        raise HTTPException(400, "This lead has no requirement text to score. Add one first.")
    post = RawPost(platform=lead.source_platform, url=lead.source_url or "", title=lead.requirement_title or "",
                   text=lead.requirement_text, company=lead.company_name, location=lead.location,
                   posted_at=lead.source_posted_at)
    results = await qualify_posts(profile, {}, [post], current.tenant.account_type)
    record_usage(db, current.tenant_id, "ai_request", 1, lead.id)
    if not results:
        lead.fit_intent = lead.fit_icp = lead.fit_urgency = 0
        lead.fit_reasoning = "The AI judged this requirement not relevant to your offerings."
    else:
        r = results[0][1]
        lead.fit_intent, lead.fit_icp, lead.fit_urgency = clamp(r.get("buying_intent")), clamp(r.get("icp_match")), clamp(r.get("urgency"))
        lead.fit_reasoning = (r.get("reasoning") or "").strip()
        text = f"{lead.requirement_title or ''} {lead.requirement_text}".lower()
        snippets = [s for s in ensure_str_list(r.get("evidence_snippets")) if s.lower()[:40] in text]
        if snippets:
            lead.evidence_snippets = snippets[:3]
    lead.fit_freshness = freshness_score(lead.source_posted_at)
    lead.fit_total = weighted_total(lead.fit_intent, lead.fit_icp, lead.fit_urgency, lead.fit_freshness,
                                    current.tenant.scoring_weights)
    lead.fit_label = fit_label(lead.fit_total)
    await db.commit()
    return lead_out(lead)


@router.post("/{lead_id}/approach")
async def recommend_approach(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured.")
    lead = await _get_lead(db, current, lead_id)
    profile = await _profile(db, current.tenant_id)
    observed = await market_intel.gather(lead.company_name or "", lead.company_website or "")
    raw = await gemini_service.generate_approach(
        prospect_name=lead.prospect_name or "the requester",
        job_title=lead.title or "decision maker",
        company={"name": lead.company_name or "Unknown", "industry": lead.company_industry or "Unknown",
                 "company_size": lead.company_size or "Unknown", "location": lead.location or "Unknown"},
        requirement_text=lead.requirement_text or lead.requirement_title or "",
        evidence_snippets=lead.evidence_snippets or [],
        opportunity_fit_total=lead.fit_total,
        company_name=profile.company_name,
        company_description=profile.description,
        services=profile.services,
        seller_context=approach_context(current.tenant.account_type),
        observed_signals=market_intel.summarise_for_prompt(observed),
    )
    approach = raw.get("recommended_approach") or {}
    intel = raw.get("market_intelligence") or {}

    def field(section: dict, key: str):
        """Read a key from its section, or from the top level if the model flattened it.

        Smaller models routinely hoist `next_action` out of `recommended_approach`,
        or drop `market_intelligence` and emit its keys bare. Insisting on the
        nested shape silently lost those values.
        """
        value = section.get(key)
        return raw.get(key) if value in (None, "", []) else value

    # The questions array is where a model that loses track keeps writing, so pull any
    # later field back out of it before trusting either list.
    questions, spilled = split_runaway_list(
        ensure_str_list(field(approach, "suggested_questions")),
        ("likely_objections", "next_action", "best_contact_time"),
    )
    objections = ensure_str_list(field(approach, "likely_objections")) or spilled.get("likely_objections", [])
    next_action = field(approach, "next_action") or " ".join(spilled.get("next_action", []))
    best_time = field(approach, "best_contact_time") or " ".join(spilled.get("best_contact_time", []))

    lead.recommended_approach = {
        "openingMessage": field(approach, "opening_message") or "",
        "suggestedQuestions": questions,
        "likelyObjections": objections,
        "nextAction": next_action or "",
        "bestContactTime": best_time or "",
        "generatedAt": utcnow().isoformat(),
    }
    market = {
        "techStack": ensure_str_list(field(intel, "tech_stack")),
        "currentNeed": field(intel, "current_need") or "",
        "hiringSignal": field(intel, "hiring_signal") or "",
        "fundingSignal": field(intel, "funding_signal") or "",
        "competitorInsight": ensure_str_list(field(intel, "competitor_insight")),
    }
    # Whatever was actually verified wins over the model's version of the same field,
    # and carries the page it came from. The rest stays inference, labelled as such,
    # so a salesperson can tell which lines they can repeat to a prospect.
    evidence: dict[str, Any] = {}
    if "techStack" in observed:
        market["techStack"] = observed["techStack"]["values"]
    for key in ("hiringSignal", "fundingSignal"):
        if key in observed:
            market[key] = observed[key]["text"]
    for key in ("techStack", "hiringSignal", "fundingSignal", "competitorInsight", "currentNeed"):
        evidence[key] = ({"basis": "observed", "sources": observed[key]["sources"]}
                         if key in observed else {"basis": "inferred", "sources": []})
    # A model that skipped the section entirely leaves every field empty. Storing that
    # would render a "Market intelligence" card saying nothing, which reads as broken;
    # leaving it unset keeps the prompt to generate it.
    lead.market_intelligence = ({**market, "evidence": evidence, "generatedAt": utcnow().isoformat()}
                                if any(market.values()) else None)
    record_usage(db, current.tenant_id, "ai_request", 1, lead.id)
    await db.commit()
    return lead_out(lead)


@router.post("/{lead_id}/enrich")
async def enrich(lead_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Queue contact discovery for this lead. Kept for API callers; the app uses /enrichment/leads/{id}/run.

    It used to read the website inside the request. It now goes through the same
    queue, robots.txt rules and address checks as everything else."""
    lead = await _get_lead(db, current, lead_id)
    if not lead.company_website and not lead.company_name:
        raise HTTPException(400, "Add the company name or website first — enrichment reads the company's public site.")
    result = await enrichment.enqueue_leads(db, current.tenant_id, [lead], retry=True)
    await db.commit()
    if result["queued"]:
        enrichment.run_soon()
    return {**lead_out(lead), "enriched": False, "queued": bool(result["queued"] or result["alreadyPending"])}
