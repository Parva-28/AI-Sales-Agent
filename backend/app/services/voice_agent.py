"""
The conversational AI sales agent used by both phone (Twilio) and in-browser
test calls. Grounded in the tenant's business profile, FAQs and campaign.
"""

import logging
import asyncio
import re
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_models import BusinessProfile, Call, Campaign, Lead, Tenant
from app.services import ai_disclosure, claim_guard, handoff, language_switch
from app.services.gemini_service import gemini_service
from app.services.languages import get_language, language_note
from app.services.persona import default_objective, handoff_party, signoff
from app.services.timezones import valid_tz

logger = logging.getLogger(__name__)

INTENTS = {"continue", "interested", "callback", "not_interested", "do_not_call", "handoff", "end"}
# The modes in which the agent speaks first. That line always says it is an AI (ai_disclosure.py).
FIRST_LINES = {"opening", "inbound"}
MAX_TURNS = 16
# How many times a qualifying question is put, while the prospect's answers do not satisfy the
# agent, before it is given up on. Given up on is recorded, never silently dropped.
QUESTION_TRIES = 3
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
    # What already passed between us and this prospect by email, when this call
    # is a callback they asked for. Empty on a first, cold call.
    prior_context: str = ""
    # Whether this call is really being recorded. Saying so when it is not is a
    # false statement to the prospect, and in many places a legal disclosure.
    recorded: bool = False
    handoff_party: str = "a member of our team"  # who follows up after the AI hands over
    # The call's place in the qualifying questions (see question_state_of). Read fresh each turn.
    question_state: dict = field(default_factory=dict)
    # Whether asking for a person can actually transfer the call.
    can_transfer: bool = False
    # Whether asking for a person gets the offer of a booking link by text.
    can_text_link: bool = False
    signoff: str = "our team"
    extra: dict[str, Any] = field(default_factory=dict)


def call_is_recorded(call: Call) -> bool:
    """Browser conversations are never recorded, and a Twilio trial cannot record."""
    from app.services.telephony import trial_limited

    return call.channel == "phone" and not trial_limited()


# Reading a call's context takes six database round trips, measured at 1.6-2.8 s
# against the Tokyo database on 25 Sep 2026: most of a turn's 4 s budget, leaving
# the model too little time to answer. So a call's context is read once (while the
# phone rings, when the opening is prepared) and reused for each of its turns. What
# can change mid-call is worked out again every turn from the call itself: whether a
# booking link may still be offered (not once it was offered, declined or sent),
# whether the call is recorded, the language, which the prospect can change, and
# whether a live transfer is possible (the person may have switched it off, their
# hours may have ended, or a transfer was already tried).
_CONTEXT_TTL_SECONDS = 1800
_CONTEXT_MAX_ENTRIES = 200
_contexts: dict[str, tuple[float, "AgentContext"]] = {}


async def call_context(db: AsyncSession, call: Call, tenant: Optional[Tenant] = None) -> AgentContext:
    """build_context for a live call (phone or browser), read once per call and then reused.

    `tenant` is the workspace a phone webhook already loaded with the call. Given, it
    decides afresh whether a live transfer is possible now; without it the answer
    from when the context was built stands, less any transfer already tried.
    """
    from app.services import booking  # imports the dialler, which imports this module

    now = time.monotonic()
    entry = _contexts.get(call.id)
    if entry and entry[0] > now:
        ctx = entry[1]
        link_handled = any(t.get("kind") in booking.MARKERS for t in call.transcript or [])
        # No database read here: this path exists to spare a live turn the round trips.
        can_transfer = (handoff.can_transfer(call, tenant) if tenant is not None
                        else ctx.can_transfer and not call.transfer_status)
        return replace(ctx, can_text_link=ctx.can_text_link and not link_handled,
                       recorded=call_is_recorded(call), language=call.language or ctx.language,
                       can_transfer=can_transfer, question_state=dict(call.question_state or {}))
    ctx = replace(await build_context(db, call), question_state=dict(call.question_state or {}))
    for key in [k for k, (expires, _) in _contexts.items() if expires <= now]:
        _contexts.pop(key, None)
    while len(_contexts) >= _CONTEXT_MAX_ENTRIES:
        _contexts.pop(next(iter(_contexts)))
    _contexts[call.id] = (now + _CONTEXT_TTL_SECONDS, ctx)
    return ctx


async def build_context(db: AsyncSession, call: Call) -> AgentContext:
    from app.services import booking  # imports the dialler, which imports this module

    profile = (await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == call.tenant_id))).scalar_one_or_none()
    lead = await db.get(Lead, call.lead_id) if call.lead_id else None
    campaign = await db.get(Campaign, call.campaign_id) if call.campaign_id else None
    tenant = await db.get(Tenant, call.tenant_id)
    account_type = tenant.account_type if tenant else None
    company = (profile.company_name if profile else "") or "our company"
    services = "; ".join(f"{s.get('name')}: {s.get('description', '')}" for s in (profile.services if profile else []) or [])
    faqs = "\n".join(f"Q: {f.get('question')}\nA: {f.get('answer')}" for f in (profile.faqs if profile else []) or [])
    return AgentContext(
        agent_name=(campaign.agent_name if campaign else "") or "Rizzon",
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
        prior_context=await _recovery_context(db, call) or await booking.followup_context(db, call),
        recorded=call_is_recorded(call),
        handoff_party=handoff_party(account_type, company, tenant.handoff_name if tenant else None),
        can_transfer=handoff.can_transfer(call, tenant),
        can_text_link=booking.may_offer(call, tenant, lead),
        signoff=signoff(account_type, company),
    )



async def _recovery_context(db: AsyncSession, call: Call) -> str:
    """What the prospect already told us by email, for a callback they asked for.

    Without this the agent would open a promised callback as though it were a
    cold call — after the person had already written in agreeing to talk. That
    reads as a different, worse company than the one they replied to.
    """
    from app.models.db_models import EmailMessage, RecoveryWorkflow

    workflow = (await db.execute(select(RecoveryWorkflow).where(
        RecoveryWorkflow.callback_call_id == call.id))).scalars().first()
    if not workflow:
        return ""
    messages = (await db.execute(select(EmailMessage).where(
        EmailMessage.workflow_id == workflow.id).order_by(EmailMessage.created_at))).scalars().all()
    lines = ["This is not a cold call. An earlier call to this prospect ended after "
             f"{workflow.disconnect_seconds}s, we emailed to explain, and they replied."]
    for message in messages:
        if message.direction == "inbound":
            lines.append(f"They wrote: {(message.body_text or '').strip()[:400]}")
        elif message.message_type == "recovery_initial":
            lines.append(f"We wrote first about: {message.subject}")
    if workflow.callback_at:
        lines.append(f"They asked to be called around this time, which is now.")
    lines.append("Open by thanking them for writing back and referring to what they said. "
                 "Do not re-introduce the company from scratch.")
    return "\n".join(lines)


def _local_now(tz: str) -> datetime:
    return datetime.now(timezone.utc).astimezone(ZoneInfo(valid_tz(tz) or "UTC"))


def _transcript_text(transcript: list[dict[str, Any]], ctx: AgentContext) -> str:
    lines = []
    for t in transcript:
        # A system note (a transfer, a consent record) is not something the prospect said.
        who = {"agent": ctx.agent_name, "system": "[Note]"}.get(t.get("speaker"), "Prospect")
        lines.append(f"{who}: {t.get('text', '')}")
    return "\n".join(lines) or "(the call has just connected — nothing said yet)"


def question_state_of(state: Optional[dict[str, Any]]) -> dict[str, Any]:
    """The call's place in its qualifying questions.

    next     index of the question that follows the last one answered or given up on
    asked    index of the question the agent put last, or None before any was put
    tries    how many times `asked` has been put without a satisfactory answer
    skipped  the questions given up on after QUESTION_TRIES, in the order they were
    """
    state = state or {}
    asked = state.get("asked")
    return {"next": int(state.get("next") or 0),
            "asked": int(asked) if asked is not None else None,
            "tries": int(state.get("tries") or 0),
            "skipped": [str(q) for q in state.get("skipped") or []]}


def question_plan(questions: list[str], state: dict[str, Any]) -> str:
    """What this turn must do about the qualifying questions, as the model is told it.

    The model judges whether the prospect's last reply answered the question put last
    (`answered`) and writes the reply for that outcome; code then moves the call on
    from the same judgement (record_question_turn), so the reply and the record agree.
    """
    if not questions:
        return "No qualifying questions for this call. Move to the next step."
    asked = state.get("asked")
    if asked is None:
        nxt = state.get("next", 0)
        if nxt >= len(questions):
            return "Every qualifying question is covered. Move to the next step."
        return ("You have not put a qualifying question yet. Set \"answered\": true only if the prospect has agreed "
                "to talk now. Then ask: \"%s\". If they have not agreed, set \"answered\": false and respond to "
                "what they said without a qualifying question." % questions[nxt])
    success = questions[asked + 1] if asked + 1 < len(questions) else None
    then = (f"ask: \"{success}\"" if success else "all questions are covered, so propose the next step")
    text = (f"You put this question: \"{questions[asked]}\". The prospect has had {state.get('tries', 0)} "
            "earlier attempt(s) at it without a satisfactory answer.\n"
            f"- If their last reply genuinely answers it, set \"answered\": true and {then}.\n"
            "- If it does not answer it (silence, filler such as \"hmm\" or \"okay\" on its own, background "
            "noise, a question back to you, another topic, or words you cannot make sense of), set "
            "\"answered\": false and ")
    if state.get("tries", 0) + 1 >= QUESTION_TRIES:
        text += ("say you will come back to that, then " + then + ". Do not ask the same question again.")
    else:
        text += ("say you did not quite catch or follow that, then ask the same question again in a simpler, "
                 f"different way: \"{questions[asked]}\".")
    return text


def record_question_turn(call: Call, turn: dict[str, Any], questions: list[str]) -> None:
    """Move the call's question progress on from this turn's `answered` judgement.

    Only the model judges an answer; what happens next is decided here, the same way every time.
    Lines that are not a question turn (a language clarification, a booking line) leave it alone.
    """
    if turn.get("kind") or not questions:
        return
    state = question_state_of(call.question_state)
    asked, answered = state["asked"], turn.get("answered")
    if asked is None:
        if answered is not True:
            return
        following = state["next"]
    elif answered is True:
        state["tries"] = 0
        state["next"] = asked + 1
        following = state["next"]
    elif state["tries"] + 1 >= QUESTION_TRIES:
        state["skipped"] = [*state["skipped"], questions[asked]]
        state["tries"] = 0
        state["next"] = asked + 1
        following = state["next"]
    else:
        state["tries"] += 1
        following = asked  # put the same question again
    # Only a line that goes on asks a question; a closing line asks nothing.
    state["asked"] = following if turn.get("intent") == "continue" and following < len(questions) else None
    call.question_state = state


def plain_greeting(ctx: AgentContext, mode: str = "opening") -> str:
    """The first line in English, for when the model has not written one."""
    recorded = " This call may be recorded for quality." if ctx.recorded else ""
    if mode == "inbound":
        return f"Hello, this is {ctx.agent_name}, an AI assistant for {ctx.company_name}.{recorded} How can I help you?"
    return (f"Hello, this is {ctx.agent_name}, an AI assistant calling on behalf of {ctx.company_name}.{recorded} "
            f"Is now a good time?")


async def agent_turn(ctx: AgentContext, transcript: list[dict[str, Any]], mode: str = "reply",
                     deadline: Optional[float] = None, extra_instruction: str = "") -> dict[str, Any]:
    """mode: opening | reply | silence | wrap_up | language_question | booking_*

    `extra_instruction` comes first in this turn's task — a language switch the
    platform has already decided, for example. The result's "language" is the
    language its reply is written in, which is what it must be spoken in.
    """
    instructions = {
        "opening": ("This is your first line of the call. Greet the prospect, say you are an AI assistant calling "
                    "on behalf of the company, {recording_disclosure}reference their requirement in a few words, "
                    "and ask if now is a good time."),
        "inbound": ("The prospect is calling you (likely returning a call or voicemail). Greet them warmly, say you are "
                    "an AI assistant for the company, {recording_disclosure}and ask how you can help."),
        "reply": ("You have already introduced yourself; do not greet them again. First decide whether the prospect "
                  "has just asked for a meeting, a call, a proposal, a quote, pricing, or for information to be sent "
                  "to them. If they have, STOP qualifying: that is a buying signal — follow the MEETING STEP. "
                  "Otherwise respond to what they said and ask your next question."),
        "silence": "The prospect has not said anything. Politely check whether they can hear you.",
        "wrap_up": "The call has run long. Thank the prospect, propose the next step, and close the call.",
        # The booking-link exchange. Code decides what happens; these only phrase it.
        "booking_unclear": ("You have just asked whether you may text them a link to choose a time with our team, "
                            "and their answer was not a clear yes or no. Respond briefly to what they said, then ask "
                            "again, plainly, whether you may text the link to this number. This is a question, not "
                            "a closing line."),
        "booking_declined": ("The prospect has not agreed to receive the booking link by text, and nothing was sent. "
                             "Do not offer it again. Acknowledge that politely, then {handoff}, and set \"intent\": "
                             "\"handoff\". If they said they are not interested at all, close politely with "
                             "\"intent\": \"not_interested\" instead."),
        "booking_unavailable": ("You offered to text a booking link, but it cannot be sent right now. Apologise "
                                "briefly, then {handoff}, and set \"intent\": \"handoff\"."),
        "booking_sent": ("The prospect agreed, and the booking link is being texted to this number now. Thank them, "
                         "say they can choose any time that suits them and will get a confirmation once they book, "
                         "and close the call politely. Never say the meeting is already booked."),
        # The question itself arrives as extra_instruction; the platform decided it.
        "language_question": "Keep \"intent\": \"continue\".",
        # The live transfer was not taken and the prospect is back with the agent.
        "transfer_failed": ("You tried to put the prospect through to {handoff_party}, but they could not take "
                            "the call just now, and the prospect is back on the line with you. Apologise "
                            "briefly, say {handoff_party} will call them back, and ask what time suits them. "
                            "If they name a time, confirm it back and set \"intent\": \"callback\" with "
                            "\"callback_at_local\". Do not offer to put them through again."),
    }
    disclosure = "mention the call may be recorded for quality, " if ctx.recorded else ""
    instructions["opening"] = instructions["opening"].format(recording_disclosure=disclosure)
    instructions["inbound"] = instructions["inbound"].format(recording_disclosure=disclosure)
    person = (f"tell them you are putting them through to {ctx.handoff_party} right now" if ctx.can_transfer
              else f"say {ctx.handoff_party} will contact them shortly")
    for key in ("booking_declined", "booking_unavailable"):
        instructions[key] = instructions[key].format(handoff=person)
    instructions["transfer_failed"] = instructions["transfer_failed"].format(handoff_party=ctx.handoff_party)
    handoff_instruction = person
    if ctx.can_text_link:
        # The platform replaces this reply with the exact offer question; asking it is
        # the only thing a handoff may do until the prospect has said yes.
        handoff_instruction = ("do not close the call: ask, as a question, \"I can text you a link to choose a "
                               "suitable time with our team. Shall I send it to this number?\" in the call's language")
    lang = get_language(ctx.language)
    prompt = gemini_service.load_prompt("call_agent_prompt.txt").format(
        agent_name=ctx.agent_name,
        company_name=ctx.company_name,
        handoff_party=ctx.handoff_party,
        handoff_instruction=handoff_instruction,
        company_description=ctx.company_description,
        services=ctx.services,
        value_props=ctx.value_props,
        faqs=ctx.faqs,
        objective=ctx.objective,
        prior_context=ctx.prior_context,
        questions="; ".join(ctx.questions),
        question_plan=(question_plan(ctx.questions, question_state_of(ctx.question_state))
                       if mode == "reply" or mode == "silence" else "Not applicable on this turn."),
        prospect=ctx.prospect_name or "the prospect",
        prospect_title=f", {ctx.prospect_title}" if ctx.prospect_title else "",
        prospect_company=ctx.prospect_company,
        requirement=ctx.requirement,
        local_time=_local_now(ctx.timezone).strftime("%A %Y-%m-%d %H:%M (%Z)"),
        language_name=lang["name"],
        language_note=language_note(ctx.language),
        transcript=_transcript_text(transcript, ctx),
        turn_instruction=extra_instruction + instructions.get(mode, instructions["reply"]),
    )
    # A live caller is waiting: the quickest providers and models answer first.
    generate = gemini_service.generate_object(prompt, fast=True)
    try:
        raw = await (asyncio.wait_for(generate, deadline) if deadline else generate)
    except (TimeoutError, asyncio.TimeoutError):
        logger.warning("Agent turn exceeded its %.1fs budget; falling back to a holding line", deadline)
        raw = {}
    except Exception:
        logger.exception("Agent turn generation failed")
        raw = {}
    reply = (raw.get("reply") or "").strip()
    answered = raw.get("answered")
    answered = answered if isinstance(answered, bool) else None
    intent = (raw.get("intent") or "continue").strip().lower()
    if intent not in INTENTS or mode in FIRST_LINES:
        # A first line only greets: nobody has asked for anything yet, and acting on another
        # intent could put the booking offer in the place of the introduction.
        intent = "continue"
    language = ctx.language
    fallback = not reply
    if fallback:
        # Said in the call's language when there is a scripted line for it, and
        # otherwise in English — in an English voice, never an English line in a
        # Hindi voice.
        if mode in FIRST_LINES:
            reply, language = plain_greeting(ctx, mode), language_switch.english_for(ctx.language)
        else:
            reply, language = language_switch.line("didnt_catch", ctx.language)
    if mode == "wrap_up" and intent == "continue":
        intent = "end"
    blocked: list[str] = []
    if not fallback:
        # Before it is spoken: a price, discount or guarantee the business never
        # approved is dropped, and the agent says it cannot promise that.
        reply, language, blocked = claim_guard.guard(reply, language, claim_guard.approved_knowledge(
            ctx.company_description, ctx.services, ctx.value_props, ctx.faqs))
    if mode in FIRST_LINES:
        # Last, so that nothing after it can take the introduction out again.
        reply = ai_disclosure.ensure(reply, language, ctx.agent_name, ctx.company_name)
    return {
        "reply": reply,
        "language": language,
        "fallback": fallback,
        "blocked": blocked,
        "intent": intent,
        "is_objection": bool(raw.get("is_objection")),
        "answered": answered,
        "callback_at": parse_callback(raw.get("callback_at_local"), ctx.timezone),
        "meeting_at": parse_callback(raw.get("meeting_at_local"), ctx.timezone) if intent in ("interested", "handoff") else None,
    }


async def language_question(db: AsyncSession, call: Call, decision: "language_switch.Decision",
                            deadline: Optional[float] = None) -> dict[str, Any]:
    """Ask which language, or say the one asked for is not available. The call goes on.

    A scripted line is used where there is one, which also saves a phone webhook the
    time of loading the full context. The model phrases it in other languages.
    """
    scripted = language_switch.scripted_question(call, decision)
    if scripted:
        reply, language = scripted
    else:
        ctx = await call_context(db, call)
        turn = await agent_turn(ctx, call.transcript or [], "language_question", deadline=deadline,
                                extra_instruction=language_switch.question_instruction(call, decision))
        reply, language = turn["reply"], turn["language"]
        if turn["fallback"]:
            key = "unsupported" if decision.action == "unsupported" else "clarify"
            reply, language = language_switch.line(key, call.language, options=language_switch.options(call),
                                                   requested=decision.requested)
    return {"reply": reply, "language": language, "intent": "continue", "is_objection": False,
            "callback_at": None, "meeting_at": None, "kind": "language_clarify"}


def parse_callback(value: Optional[str], tz: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        local = datetime.strptime(str(value).strip()[:16], "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(valid_tz(tz) or "UTC"))
        return local.astimezone(timezone.utc)
    except ValueError:
        return None


# An unanswered mobile hands the call to a voicemail service, which answers and talks
# like a person. Twilio's own machine detection is refused on trial accounts, so the
# greeting is the only signal left — and these are instructions no prospect gives.
VOICEMAIL_GREETING = re.compile(
    r"leave (a|your|the)\s+(message|voicemail|voice mail)"
    r"|record (a|your)\s+(message|voicemail)"
    r"|(after|at) the (tone|beep)"
    r"|(reached|calling) the voice\s?mail"
    r"|voice\s?mail (box|service|system)"
    r"|संदेश\s*छोड़|बीप के बाद|मैसेज रिकॉर्ड",
    re.I,
)


# Carrier and handset greetings vary, and speech recognition often catches only a
# fragment of one: "Trying to reach is not available" was everything a live call
# heard on 20 Sep 2026, because the agent's own greeting played over the start of
# it. Each of these alone is something a person might say — a colleague answering
# with "he is not available" — so two are required before treating a line as a
# machine. Talking over a real prospect is the worse mistake.
MACHINE_HINTS = (
    re.compile(r"trying to (reach|call)", re.I),
    re.compile(r"(number|person|party|subscriber|customer) (you|that you)\s*(have |are |is )?\s*(dial|call|reach)", re.I),
    re.compile(r"\bsubscriber\b", re.I),
    re.compile(r"(is|are) (not available|unavailable|currently unavailable)", re.I),
    re.compile(r"switched off|out of (the )?coverage|not responding", re.I),
    re.compile(r"(try|call) (your call )?again later", re.I),
    re.compile(r"call (cannot|can ?not|could not) be (completed|connected)", re.I),
    re.compile(r"उपलब्ध नहीं|स्विच ऑफ", re.I),
)


def sounds_like_voicemail(text: str) -> bool:
    """Whether what was just heard is a machine rather than a person.

    An instruction to leave or record a message settles it on its own. Otherwise two
    separate signs of a network or handset greeting are needed, because a person
    saying "I am not available right now" is a person.
    """
    text = text or ""
    if VOICEMAIL_GREETING.search(text):
        return True
    return sum(1 for hint in MACHINE_HINTS if hint.search(text)) >= 2


def voicemail_text(ctx: AgentContext, retry_at: Optional[datetime] = None) -> str:
    """The message of last resort: used when no AI key is configured, or the model fails.

    Deliberately plain. `compose_voicemail` is what normally speaks.
    """
    if ctx.voicemail_message:
        return ctx.voicemail_message
    who = f"Hi {ctx.prospect_name}, " if ctx.prospect_name else "Hello, "
    when = ""
    if retry_at:
        local = retry_at.astimezone(ZoneInfo(valid_tz(ctx.timezone) or "UTC"))
        when = f" I'll try again around {local.strftime('%I:%M %p').lstrip('0')}."
    return (f"{who}this is {ctx.agent_name}, an AI assistant calling on behalf of {ctx.company_name} about "
            f"{_first_sentence(ctx.requirement, 140)}.{when} If it's easier, just call this number back and "
            f"{ctx.handoff_party} will pick it up. Thank you!")


def _first_sentence(text: str, limit: int) -> str:
    """Trim to a sentence boundary — a voicemail cut off mid-word sounds broken."""
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for stop in (". ", "; ", ", "):
        if stop in cut:
            return cut[: cut.rfind(stop)]
    return cut[: cut.rfind(" ")] if " " in cut else cut


async def compose_voicemail(ctx: AgentContext, retry_at: Optional[datetime] = None) -> str:
    """Write the voicemail with the LLM: why we called, and what happens next.

    A voicemail is the only thing the prospect hears when nobody picks up, so it has
    to stand on its own — who is calling, the reason in their own terms, and a
    concrete next step. A fixed template cannot summarise a requirement it has never
    seen, so the model writes it and the template is only the fallback.
    """
    if ctx.voicemail_message:  # the workspace wrote their own; never override it
        return ctx.voicemail_message
    if not gemini_service.is_configured():
        return voicemail_text(ctx, retry_at)

    lang = get_language(ctx.language)
    when = ("You are NOT calling again automatically. Invite them to return the call on this number. "
            "You do not know the number, so never say any digits.")
    if retry_at:
        local = retry_at.astimezone(ZoneInfo(valid_tz(ctx.timezone) or "UTC"))
        spoken = local.strftime("%A at %I:%M %p").replace(" 0", " ")
        when = (f'You WILL call again automatically. Say that time exactly as written here: "{spoken}". '
                f"Do not convert it, reword it, or add a time zone.")

    prompt = f"""Write a voicemail message to leave on a prospect's answering machine.

You are {ctx.agent_name}, an AI assistant calling on behalf of {ctx.company_name}.
What {ctx.company_name} does: {ctx.company_description or ctx.services}
Who you called: {ctx.prospect_name or 'the person'} at {ctx.prospect_company}
Why you called (their own publicly posted requirement): {ctx.requirement}
Who will follow up: {ctx.handoff_party}
Next step: {when}

Rules:
- 45 words or fewer. It is spoken aloud, so use plain sentences and no bullet points.
- Say you are an AI assistant. Never pretend to be a person.
- Summarise WHY you are calling in their terms, from the requirement above.
- State ONLY facts given above. Never say a phone number, an email address, a price, a discount,
  a deadline, or the name of anyone not named above. You do not know their phone number: if you
  ask them to call back, say "on this number" and give no digits.
- Write the whole message in {lang["name"]}, including the greeting. {language_note(ctx.language)}
- Output the message text only: no quotes, no labels, no translation, no explanation."""

    try:
        message = (await gemini_service.generate_text(prompt, fast=True)).strip().strip('"')
    except Exception:
        logger.exception("Voicemail composition failed; using the fallback message")
        return voicemail_text(ctx, retry_at)
    if not message:
        return voicemail_text(ctx, retry_at)
    return ai_disclosure.ensure(message, ctx.language, ctx.agent_name, ctx.company_name)
