"""
Composing and queueing the recovery emails.

Everything the AI is allowed to say comes from the tenant's approved
`BusinessProfile` and the lead's own published requirement. The prompt forbids
inventing anything else, and `_sanitise` is the second line of defence: it drops
a draft that smuggled in a price or a guarantee and falls back to a template
built only from stored fields. An email that quietly fabricates a discount would
do more damage than sending nothing.

Messages are written to `email_messages` and picked up by `email_outbox`. The
row is the queue, so a crash between composing and sending loses nothing and a
retry reuses the same row instead of emailing the prospect twice.
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.db_models import (BusinessProfile, Campaign, EmailMessage, Lead, RecoveryWorkflow,
                                  Tenant, utcnow)
from app.services.gemini_service import gemini_service
from app.services.languages import get_language
from app.services.recovery import RecoverySettings, usable_email

logger = logging.getLogger(__name__)

MAX_BODY_CHARS = 2400

# Claims the AI must never make on a client's behalf. Matching one means the
# draft is discarded, not edited: a half-scrubbed sales promise is still a
# promise, and the templated fallback is always safe to send.
FORBIDDEN = (
    # Any percentage at all: "40% off", "cut costs 40%", "40% faster" are all
    # claims the platform cannot stand behind, and a recovery email never
    # needs a number to do its job.
    r"\d+(\.\d+)?\s*%",
    r"\b(discount|rebate|cashback)\b",
    r"\b(guarantee|guaranteed|warranty)\b",
    r"\b(iso|soc\s*2|hipaa|gdpr)[\s-]*(certified|compliant)\b",
    r"\b(free trial|money[- ]back|no obligation refund)\b",
    r"\b(cheapest|lowest price|best price|number one|#1|market leader)\b",
    r"[$£€₹]\s?\d",
    r"\b\d+\s*(usd|eur|gbp|inr)\b",
)
_FORBIDDEN_RE = [re.compile(p, re.I) for p in FORBIDDEN]


def _domain(url: str) -> str:
    try:
        host = urlparse(url if "//" in url else f"https://{url}").netloc
        return host[4:] if host.startswith("www.") else host
    except ValueError:
        return ""


def sender_identity(tenant: Tenant, profile: Optional[BusinessProfile]) -> tuple[str, str, str]:
    """From address, display name and reply-to.

    The platform's verified domain does the sending — a tenant's own domain would
    fail SPF/DKIM and land in spam — but the display name is the tenant's company
    so the prospect recognises who is writing.
    """
    company = (profile.company_name if profile else "") or tenant.name
    from_email = settings.resend_from_email
    from_name = f"{company} via {settings.resend_from_name}" if settings.resend_from_name else company
    return from_email, from_name, (settings.resend_reply_to or from_email)


def _source_description(lead: Lead, mention_source: bool) -> str:
    """How to explain where the requirement was found, without sounding invasive."""
    if not mention_source or not lead.source_platform:
        return "(do not mention where the requirement was found)"
    return (f"a publicly posted requirement on {lead.source_platform}"
            if lead.source_platform else "a publicly posted requirement")


def _signoff(company: str) -> str:
    return f"— The {company} team"


def _fallback(lead: Lead, profile: Optional[BusinessProfile], company: str,
              config: RecoverySettings) -> tuple[str, str]:
    """A plain email assembled only from stored fields.

    Used when the model is unavailable or produced something unusable. It is
    duller than a written draft and that is fine — every sentence is traceable
    to a value the tenant themselves supplied.
    """
    name = (lead.prospect_name or "").split(" ")[0]
    greeting = f"Hi {name}," if name else "Hello,"
    requirement = (lead.requirement_title or "").strip()
    description = (profile.description if profile else "").strip()
    website = (profile.website if profile else "").strip()

    lines = [greeting, ""]
    lines.append(f"You may have just received a brief call from an automated assistant on behalf of {company}. "
                 "It rang off before there was any chance to explain, so here is the context in writing.")
    lines.append("")
    if requirement and config.mention_source and lead.source_platform:
        lines.append(f"We got in touch because of a publicly posted requirement on {lead.source_platform}"
                     f" about {requirement}.")
    elif requirement:
        lines.append(f"We got in touch about {requirement}.")
    else:
        lines.append(f"We got in touch because {company} may be able to help with work your team is planning.")
    if description:
        lines.append("")
        lines.append(description[:400])
    if website:
        lines.append("")
        lines.append(f"More about us: {website}")
    lines.append("")
    lines.append("If this is useful, just reply to this email — and let us know a time that suits if you would "
                 "rather talk. If it is not, reply and say so and we will stop contacting you.")
    lines.append("")
    lines.append(_signoff(company))
    subject = f"About your {requirement}"[:70] if requirement else f"Why {company} called"[:70]
    return subject, "\n".join(lines)


def _sanitise(subject: str, body: str, company: str) -> Optional[tuple[str, str]]:
    """Accept the draft only if it is clean. Returns None to force the fallback."""
    subject = " ".join((subject or "").split())[:140]
    body = (body or "").strip()
    if not subject or len(body) < 60 or len(body) > MAX_BODY_CHARS:
        return None
    if "<" in body and ">" in body and re.search(r"</?(p|div|br|a|span|table)\b", body, re.I):
        return None  # HTML leaked into a plain-text email
    for pattern in _FORBIDDEN_RE:
        if pattern.search(body) or pattern.search(subject):
            logger.warning("Recovery draft rejected: it made an unsupported claim (%s)", pattern.pattern)
            return None
    if "{" in body or "}" in body:
        return None  # an unfilled template placeholder
    signoff = _signoff(company)
    if signoff not in body:
        body = f"{body.rstrip()}\n\n{signoff}"
    return subject, body


async def compose(db: AsyncSession, lead: Lead, campaign: Optional[Campaign],
                  config: RecoverySettings) -> tuple[str, str]:
    """Write the first recovery email. Always returns something sendable."""
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == lead.tenant_id))).scalar_one_or_none()
    tenant = await db.get(Tenant, lead.tenant_id)
    company = (profile.company_name if profile else "") or (tenant.name if tenant else "our company")

    services = "; ".join(
        f"{s.get('name')}: {s.get('description', '')}" for s in ((profile.services if profile else []) or [])
    )[:1200]
    source_rule = ("You may refer to the requirement being publicly posted, but never describe how it was "
                   "collected and never name a scraping or monitoring process."
                   if config.mention_source else
                   "Do not mention where the requirement was found at all.")

    prompt = gemini_service.load_prompt("recovery_email_prompt.txt").format(
        company_name=company,
        company_website=(profile.website if profile else "") or "(none given)",
        company_description=(profile.description if profile else "") or "(none given)",
        services=services or "(none given)",
        value_props="; ".join((profile.value_propositions if profile else []) or [])[:600] or "(none given)",
        prospect_name=lead.prospect_name or "(unknown)",
        prospect_title=lead.title or "(unknown)",
        prospect_company=lead.company_name or "their organisation",
        requirement=(lead.requirement_title or lead.requirement_text[:500] or "(not stated)"),
        source_description=_source_description(lead, config.mention_source),
        source_rule=source_rule,
        language=get_language(lead.preferred_language or (campaign.language if campaign else "en"))["name"],
        signoff=_signoff(company),
    )

    try:
        raw = await gemini_service.generate_object(prompt)
        cleaned = _sanitise(str(raw.get("subject") or ""), str(raw.get("body") or ""), company)
        if cleaned:
            return cleaned
        logger.info("Recovery draft for lead %s was unusable; sending the templated email", lead.id)
    except Exception:
        logger.exception("Recovery email generation failed for lead %s", lead.id)
    return _fallback(lead, profile, company, config)


def new_message_id() -> str:
    """An RFC 5322 Message-ID on the sending domain, so replies thread back."""
    domain = _domain(settings.resend_from_email.split("@")[-1] if "@" in settings.resend_from_email
                     else settings.public_base_url) or "khoj.ai"
    return f"<{uuid.uuid4().hex}@{domain}>"


async def queue_message(db: AsyncSession, workflow: RecoveryWorkflow, lead: Lead, *,
                        subject: str, body: str, message_type: str, followup_number: int = 0,
                        authored_by: str = "ai", in_reply_to: Optional[str] = None,
                        thread_root_id: Optional[str] = None,
                        send_at: Optional[datetime] = None,
                        requires_approval: bool = False,
                        answer_sources: Optional[list[str]] = None) -> Optional[EmailMessage]:
    """Write one outbound email into the queue. The caller commits.

    The idempotency key is derived from the workflow and the message's place in
    the sequence, so replaying a job reuses the row rather than sending again.

    `requires_approval` parks the row at `pending` with no send time, which keeps
    it out of the outbox entirely until a person releases it. The draft is a
    queue row either way — there is no second table and no second send path.
    """
    to_email = usable_email(lead.email)
    if not to_email:
        return None
    tenant = await db.get(Tenant, lead.tenant_id)
    profile = (await db.execute(select(BusinessProfile).where(
        BusinessProfile.tenant_id == lead.tenant_id))).scalar_one_or_none()
    from_email, from_name, reply_to = sender_identity(tenant, profile)

    key = f"{workflow.id}:{message_type}:{followup_number}"
    existing = (await db.execute(select(EmailMessage).where(
        EmailMessage.tenant_id == lead.tenant_id, EmailMessage.idempotency_key == key))).scalar_one_or_none()
    if existing:
        return existing

    message = EmailMessage(
        tenant_id=lead.tenant_id,
        lead_id=lead.id,
        campaign_id=workflow.campaign_id,
        workflow_id=workflow.id,
        direction="outbound",
        message_type=message_type,
        followup_number=followup_number,
        authored_by=authored_by,
        from_email=from_email,
        to_email=to_email,
        subject=subject[:500],
        body_text=body,
        message_id=new_message_id(),
        in_reply_to=in_reply_to,
        thread_root_id=thread_root_id,
        delivery_status="queued",
        idempotency_key=key,
        # A draft awaiting review has no send time at all: even if the approval
        # filter were removed, the outbox's own "due" test would skip it.
        next_attempt_at=None if requires_approval else (send_at or utcnow()),
        approval_status="pending" if requires_approval else "not_required",
        answer_sources=list(answer_sources or []),
        meta={"replyTo": reply_to, "fromName": from_name},
    )
    # The first message in a workflow is its own thread root.
    if not message.thread_root_id:
        message.thread_root_id = message.message_id
    db.add(message)
    return message
