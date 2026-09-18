"""
The conversational AI sales agent used by both phone (Twilio) and in-browser
test calls. Grounded in the tenant's business profile, FAQs and campaign.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import BusinessProfile, Call, Campaign, Lead, Tenant
from app.services.gemini_service import gemini_service
from app.services.languages import get_language, language_note
from app.services.persona import default_objective, handoff_party, signoff
from app.services.timezones import valid_tz

logger = logging.getLogger(__name__)

INTENTS = {"continue", "interested", "callback", "not_interested", "do_not_call", "handoff", "end"}
MAX_TURNS = 16
DEFAULT_QUESTIONS = [
    "What is driving this requirement right now?",
    "What timeline are you working towards?",
    "Is there a budget allocated, and who else is involved in the decision?",
]


@dataclass
class AgentContext:
    agent_name: str
    company_name: str
    company_description: str
    services: str
    value_props: str
    faqs: str
    objective: str
    questions: list[str]
    prospect_name: str
    prospect_title: str
    prospect_company: str
    requirement: str
    language: str
    timezone: str
    voicemail_message: str = ""
    # Whether this call is really being recorded. Saying so when it is not is a
    # false statement to the prospect, and in many places a legal disclosure.
    recorded: bool = False
    handoff_party: str = "a member of our team"  # who follows up after the AI hands over
    signoff: str = "our team"
    extra: dict[str, Any] = field(default_factory=dict)


def call_is_recorded(call: Call) -> bool:
    """Browser conversations are never recorded, and a Twilio trial cannot record."""
    from app.services.telephony import trial_limited

    return call.channel == "phone" and not trial_limited()


async def build_context(db: AsyncSession, call: Call) -> AgentContext:
    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == call.tenant_id))).scalar_one_or_none()
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    campaign = await db.get(Campaign, call.campaign_id) if call.campaign_id else None
    tenant = await db.get(Tenant, call.tenant_id)
    account_type = tenant.account_type if tenant else None
    company = (profile.company_name if profile else "") or "our company"
    services = "; ".join(f"{s.get('name')}: {s.get('description', '')}" for s in (profile.services if profile else []) or [])
    faqs = "\n".join(f"Q: {f.get('question')}\nA: {f.get('answer')}" for f in (profile.faqs if profile else []) or [])
    return AgentContext(
        agent_name=(campaign.agent_name if campaign else "") or "Maya",
        company_name=company,
        company_description=(profile.description if profile else "") or "",
        services=services or "(not specified)",
        value_props="; ".join(profile.value_propositions or []) if profile else "",
        faqs=faqs or "(none provided)",
        objective=(campaign.objective if campaign and campaign.objective else default_objective(account_type, company)),
        questions=(campaign.qualifying_questions if campaign and campaign.qualifying_questions else DEFAULT_QUESTIONS),
        prospect_name=(lead.prospect_name if lead and lead.prospect_name else ""),
        prospect_title=(lead.title if lead and lead.title else ""),
        prospect_company=(lead.company_name if lead and lead.company_name else "their organisation"),
        requirement=((lead.requirement_title or lead.requirement_text[:400]) if lead else "") or "a general enquiry",
        language=call.language or "en",
        timezone=valid_tz(lead.timezone if lead else None) or (campaign.default_timezone if campaign else "UTC") or "UTC",
        voicemail_message=(campaign.voicemail_message if campaign else "") or "",
        recorded=call_is_recorded(call),
        handoff_party=handoff_party(account_type, company),
        signoff=signoff(account_type, company),
    )


def _local_now(tz: str) -> datetime:
    return datetime.now(timezone.utc).astimezone(ZoneInfo(valid_tz(tz) or "UTC"))


def _transcript_text(transcript: list[dict[str, Any]], ctx: AgentContext) -> str:
    lines = []
    for t in transcript:
        who = ctx.agent_name if t.get("speaker") == "agent" else "Prospect"
        lines.append(f"{who}: {t.get('text', '')}")
    return "\n".join(lines) or "(the call has just connected — nothing said yet)"


async def agent_turn(ctx: AgentContext, transcript: list[dict[str, Any]], mode: str = "reply") -> dict[str, Any]:
    """mode: opening | reply | silence | wrap_up"""
    instructions = {
        "opening": ("This is your first line of the call. Greet the prospect, say you are an AI assistant calling "
                    "on behalf of the company, {recording_disclosure}reference their requirement in a few words, "
                    "and ask if now is a good time."),
        "inbound": ("The prospect is calling you (likely returning a call or voicemail). Greet them warmly, say you are "
                    "an AI assistant for the company, {recording_disclosure}and ask how you can help."),
        "reply": ("You have already introduced yourself; do not greet them again. First decide whether the prospect "
                  "has just asked for a meeting, a call, a proposal, a quote, pricing, or for information to be sent "
                  "to them. If they have, STOP qualifying: that is a buying signal — hand the conversation over and "
                  "set intent to interested. Otherwise respond to what they said and ask your next question."),
        "silence": "The prospect has not said anything. Politely check whether they can hear you.",
        "wrap_up": "The call has run long. Thank the prospect, propose the next step, and close the call.",
    }
    disclosure = "mention the call may be recorded for quality, " if ctx.recorded else ""
    instructions["opening"] = instructions["opening"].format(recording_disclosure=disclosure)
    instructions["inbound"] = instructions["inbound"].format(recording_disclosure=disclosure)
    lang = get_language(ctx.language)
    prompt = gemini_service.load_prompt("call_agent_prompt.txt").format(
        agent_name=ctx.agent_name,
        company_name=ctx.company_name,
        handoff_party=ctx.handoff_party,
        company_description=ctx.company_description,
        services=ctx.services,
        value_props=ctx.value_props,
        faqs=ctx.faqs,
        objective=ctx.objective,
        questions="; ".join(ctx.questions),
        prospect=ctx.prospect_name or "the prospect",
        prospect_title=f", {ctx.prospect_title}" if ctx.prospect_title else "",
        prospect_company=ctx.prospect_company,
        requirement=ctx.requirement,
        local_time=_local_now(ctx.timezone).strftime("%A %Y-%m-%d %H:%M (%Z)"),
        language_name=lang["name"],
        language_note=language_note(ctx.language),
        transcript=_transcript_text(transcript, ctx),
        turn_instruction=instructions.get(mode, instructions["reply"]),
    )
    try:
        raw = await gemini_service.generate_object(prompt)
    except Exception:
        logger.exception("Agent turn generation failed")
        raw = {}
    reply = (raw.get("reply") or "").strip()
    intent = (raw.get("intent") or "continue").strip().lower()
    if intent not in INTENTS:
        intent = "continue"
    if not reply:
        reply = ("Sorry, I didn't catch that — could you say it again?" if mode != "opening" else
                 f"Hello, this is {ctx.agent_name}, an AI assistant calling on behalf of {ctx.company_name}. Is now a good time?")
    if mode == "wrap_up" and intent == "continue":
        intent = "end"
    return {
        "reply": reply,
        "intent": intent,
        "is_objection": bool(raw.get("is_objection")),
        "callback_at": parse_callback(raw.get("callback_at_local"), ctx.timezone),
    }


def parse_callback(value: Optional[str], tz: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        local = datetime.strptime(str(value).strip()[:16], "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(valid_tz(tz) or "UTC"))
        return local.astimezone(timezone.utc)
    except ValueError:
        return None


def voicemail_text(ctx: AgentContext) -> str:
    if ctx.voicemail_message:
        return ctx.voicemail_message
    who = f"Hi {ctx.prospect_name}, " if ctx.prospect_name else "Hello, "
    return (f"{who}this is {ctx.agent_name}, an AI assistant calling on behalf of {ctx.company_name} about "
            f"{ctx.requirement[:120]}. We'd love to help — we'll try you again soon, or {ctx.handoff_party} will reach out. Thank you!")
