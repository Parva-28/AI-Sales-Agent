"""
Ask KHOJ: in-app help that answers "how do I…?" and can point at the button.

The answers come only from the written guide below, one topic per thing a person
can do in the app. The AI's job is to pick the topic that fits the question and
say its answer plainly in the person's language; which page opens and which
button lights up is decided here, from the topic, never by the AI. With no AI
configured the question is matched to a topic by its words instead, and the
written answer is returned as it is.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

from app.services.gemini_service import gemini_service
from app.services.languages import LANGUAGES
from app.services.persona import is_individual

logger = logging.getLogger(__name__)

COMPANY, INDIVIDUAL, BOTH = ("company",), ("individual",), ("company", "individual")
MAX_ANSWER = 600  # characters; a help answer is a few sentences


@dataclass(frozen=True)
class Topic:
    id: str
    who: tuple[str, ...]
    title: str
    answer: str
    # What "Show me" lights up: a `data-tour` value, and the page it is on when it is
    # not on every page (menu items are).
    target: Optional[str] = None
    path: Optional[str] = None
    keywords: tuple[str, ...] = field(default=())


TOPICS: tuple[Topic, ...] = (
    Topic("what_is", COMPANY, "What KHOJ does",
          "KHOJ finds people who are already asking online to buy what you sell, shows how well each one fits, "
          "and lets your AI agent call them for you. Nothing is sent and nobody is called until you press the button.",
          keywords=("khoj", "about the app", "purpose", "explain", "what can")),
    Topic("what_is_individual", INDIVIDUAL, "What KHOJ does",
          "KHOJ finds work that matches your skills, and a personal AI agent answers companies who want to hire you. "
          "Every opportunity links to the post it came from.",
          keywords=("khoj", "about the app", "purpose", "explain", "what can")),
    Topic("find_buyers", COMPANY, "Find buyers",
          "Open Lead Discovery in the menu, or press Discover leads on your Overview. Type what you sell and the city, "
          "then press Search. KHOJ searches public posts, tenders and job boards for people asking for it. Every result "
          "links to the post it came from, and nobody is contacted while it searches.",
          target="nav.discover",
          keywords=("find", "search", "discover", "buyer", "customer", "new lead", "get lead", "client")),
    Topic("check_leads", COMPANY, "Check your leads",
          "Open Lead Management. Each lead has a match score from 0 to 100 with the reasons behind it, and a link to "
          "the post it came from. Open a lead to read it, edit its details, or mark it reviewed.",
          target="nav.leads",
          keywords=("score", "match", "fit", "check", "lead list", "manage", "my leads", "sort", "filter")),
    Topic("contact_details", COMPANY, "Find a lead's phone or email",
          "Open the lead in Lead Management and press Find missing contacts. KHOJ looks only at the company's public "
          "website (and the Hunter service, if your workspace has it) and shows where each detail came from. It never "
          "makes up contact details.",
          target="nav.leads",
          keywords=("phone number", "email", "contact", "missing", "enrich", "number of lead")),
    Topic("import_leads", COMPANY, "Import your own list",
          "Press Import leads on your Overview. Upload a .csv or Excel file of up to 5,000 rows; each row needs a phone "
          "number or an email. You match the columns before anything is saved.",
          target="dash.import", path="/dashboard",
          keywords=("import", "upload", "csv", "excel", "xlsx", "spreadsheet", "sheet", "my list", "existing")),
    Topic("practice_call", COMPANY, "Practise with your AI agent",
          "Open Live Call Demo and talk to your AI sales agent in the browser, by speaking or typing. It is free and "
          "nobody real is called. It only says what you approved about your business.",
          target="nav.testCall",
          keywords=("test", "practice", "practise", "demo", "try", "hear", "sound", "listen")),
    Topic("call_one_lead", COMPANY, "Call one lead now",
          "Open the lead in Lead Management and press Call now with AI. Choose the language the AI starts in, then "
          "place the call. AI calling unlocks once your business details are approved.",
          target="nav.leads",
          keywords=("call now", "call this", "call one", "single call", "call a lead")),
    Topic("start_campaign", COMPANY, "Let the AI call your leads",
          "Open Campaigns and create a new campaign: pick the leads and the calling hours. Your AI agent calls them for "
          "you, says it is an AI assistant and that the call is recorded, and always skips Do-Not-Call numbers. "
          "Calling unlocks once your business details are approved.",
          target="nav.campaigns",
          keywords=("campaign", "calling", "auto", "dial", "call my leads", "call all", "bulk", "ai call")),
    Topic("calling_locked", COMPANY, "Why AI calling is locked",
          "AI calling unlocks once our team approves your business details, and a phone line is set up under "
          "Settings, Calling. Until then you can find leads and practise in Live Call Demo.",
          target="tab.calling", path="/settings?tab=calling",
          keywords=("locked", "calling locked", "call locked", "cannot call", "can't call", "cant call", "disabled",
                    "approval", "approved", "pending", "not working", "unlock")),
    Topic("business_details", COMPANY, "Change what the AI says about you",
          "Open Settings, Business profile. Your AI agent only talks about what is written and approved there, so keep "
          "your services and details up to date.",
          target="tab.business", path="/settings?tab=business",
          keywords=("business", "profile", "company detail", "service", "offering", "what the ai says", "edit company")),
    Topic("call_results", COMPANY, "See how your calls went",
          "Open Call Outcomes. After each call you get the whole conversation written out, the recording, a short "
          "summary and what the buyer wants next.",
          target="nav.callOutcomes",
          keywords=("result", "outcome", "transcript", "recording", "summary", "how did", "call history", "what happened")),
    Topic("interested", COMPANY, "Find buyers who said yes",
          "Open Qualification Review. Buyers who asked for a meeting, a price or a proposal on a call are listed there "
          "with the next step. The AI stops calling them so you can follow up yourself.",
          target="nav.prospects",
          keywords=("interested", "hot", "said yes", "qualified", "follow up", "prospect", "who wants")),
    Topic("live_transfer", COMPANY, "Let buyers talk to a real person",
          "Go to Settings, Calling and set who answers and their phone number. When a buyer asks for a person, that "
          "phone rings first and they press 1 to take the call. You can switch live transfers on or off there, or when "
          "you place an AI call.",
          target="tab.calling", path="/settings?tab=calling",
          keywords=("transfer", "real person", "human", "talk to me", "forward", "divert", "handoff", "connect me")),
    Topic("do_not_call", BOTH, "Stop calling a number",
          "Open Settings, Do-Not-Call and add the number. Campaigns always skip numbers on that list, and anyone who "
          "asks not to be called on a call is added for you.",
          target="tab.dnc", path="/settings?tab=dnc",
          keywords=("do not call", "dnc", "stop calling", "block", "opt out", "remove number", "unsubscribe")),
    Topic("meetings", COMPANY, "See booked meetings",
          "Open Meetings. Meetings that buyers booked through the link the AI texted them appear there, with times "
          "and links from Calendly.",
          target="nav.meetings",
          keywords=("meeting", "booking", "booked", "calendly", "appointment", "schedule")),
    Topic("languages", COMPANY, "Call in other languages",
          "When you place a call, choose the language the AI starts in. If the buyer switches to another supported "
          "language, the AI switches too. You can try this for free in Live Call Demo.",
          target="nav.testCall",
          keywords=("language", "hindi", "gujarati", "tamil", "marathi", "bengali", "english", "translate")),
    Topic("integrations", BOTH, "Connect your CRM",
          "Open Settings, CRM & integrations to bring leads in from your CRM, website forms or Zapier, and send "
          "interested buyers back.",
          target="tab.integrations", path="/settings?tab=integrations",
          keywords=("crm", "integration", "zapier", "hubspot", "connect", "webhook", "salesforce")),
    Topic("analytics", COMPANY, "See your numbers",
          "Open Analytics for discovery, qualification and calling performance, worked out live from your own workspace.",
          target="nav.analytics",
          keywords=("analytics", "report", "numbers", "performance", "stats", "chart", "conversion")),
    Topic("plan", BOTH, "Change your plan",
          "Open Billing in the menu to see your plan, what it includes, and upgrade.",
          target="nav.plans",
          keywords=("plan", "billing", "upgrade", "price", "pay", "subscription", "trial", "cost", "invoice")),
    Topic("walkthrough", BOTH, "Take the walkthrough again",
          "Press Website walkthrough at the top of the screen. It shows the whole journey step by step in about "
          "two minutes.",
          target="topbar.walkthrough",
          keywords=("tour", "walkthrough", "guide", "how to use", "start", "beginner", "new here", "help")),
    # For people looking for work.
    Topic("find_work", INDIVIDUAL, "Find work",
          "Open Find Opportunities and search with your skills. KHOJ looks through freelance sites, job boards and "
          "tenders for clients asking for that. Every result links to the original post.",
          target="nav.discover",
          keywords=("find", "search", "work", "job", "gig", "project", "client", "discover")),
    Topic("opportunities", INDIVIDUAL, "Check your opportunities",
          "Open Opportunities. Each one shows what the client needs and a match score that explains why it suits you, "
          "with a short pitch you can use.",
          target="nav.leads",
          keywords=("opportunit", "score", "match", "pitch", "apply", "fit")),
    Topic("companies", INDIVIDUAL, "Companies who want you",
          "Open Companies. When a company wants to work with you, your personal AI agent answers its first questions, "
          "and you can read every conversation there.",
          target="nav.matches",
          keywords=("compan", "conversation", "agent", "hire", "recruiter", "interested in me")),
    Topic("my_profile", INDIVIDUAL, "Your profile",
          "Open My Profile. It is everything your AI agent knows about you. Keep your skills and experience up to date, "
          "and choose whether companies can find you.",
          target="nav.myProfile",
          keywords=("profile", "skill", "experience", "resume", "cv", "visible", "about me")),
    Topic("meetings_individual", INDIVIDUAL, "Meeting invitations",
          "Open Meetings. When a company wants to meet you after talking to your agent, the invitation appears there "
          "for you to accept or decline.",
          target="nav.meetings",
          keywords=("meeting", "interview", "invitation", "invite", "intro call", "schedule")),
)

# Why calling is locked, in words the AI may repeat (it must not guess at this).
BLOCKER_FACT = {
    None: "AI calling is ready to use in this workspace.",
    "plan": "AI calling is not part of this workspace's plan; it can be added under Billing.",
    "review": "AI calling is locked until our team approves the business details, which is in progress.",
    "rejected": "AI calling is locked because the business details were not approved; they can be changed under "
                "Settings, Business profile.",
    "telephony": "AI calling is approved but no phone line is set up yet; that is done under Settings, Calling.",
}


def topics_for(account_type: Optional[str]) -> list[Topic]:
    who = "individual" if is_individual(account_type) else "company"
    return [t for t in TOPICS if who in t.who]


def _words(text: str) -> str:
    return " " + re.sub(r"[^\w']+", " ", text.lower()).strip() + " "


def match_topic(question: str, topics: list[Topic]) -> Optional[Topic]:
    """The topic whose words best match the question, for when no AI is available."""
    q = _words(question)
    best, best_score = None, 0
    for topic in topics:
        # Keywords match at the start of a word, so "transcript" also finds "transcripts".
        score = sum(len(k) for k in topic.keywords if f" {k}" in q)
        if score > best_score:
            best, best_score = topic, score
    return best


# Unicode blocks of the languages written in their own script.
SCRIPTS = {"hi": (0x0900, 0x097F), "mr": (0x0900, 0x097F), "gu": (0x0A80, 0x0AFF), "bn": (0x0980, 0x09FF),
           "pa": (0x0A00, 0x0A7F), "ta": (0x0B80, 0x0BFF), "te": (0x0C00, 0x0C7F), "kn": (0x0C80, 0x0CFF),
           "ml": (0x0D00, 0x0D7F)}


def in_language(text: str, language: str) -> bool:
    """Whether `text` is written in the script of `language`, where that can be told by script.

    Menu and button names stay in English, so most of the letters, not all, must be in the script.
    """
    block = SCRIPTS.get(language.split("-")[0])
    if not block:
        return True
    letters = [ch for ch in text if ch.isalpha()]
    native = sum(1 for ch in letters if block[0] <= ord(ch) <= block[1])
    return bool(letters) and native / len(letters) >= 0.4


def _language_name(code: str) -> str:
    return (LANGUAGES.get(code) or {}).get("name") or {"gu": "Gujarati", "es": "Spanish"}.get(code, "English")


def _out(topic: Optional[Topic], answer: Optional[str], source: str) -> dict:
    return {
        "answer": answer,
        "topicId": topic.id if topic else None,
        "title": topic.title if topic else None,
        "target": topic.target if topic else None,
        "path": topic.path if topic else None,
        "source": source,
    }


async def answer(question: str, language: str, account_type: Optional[str], blocker: Optional[str]) -> dict:
    """Answer a "how do I…" question from the guide.

    source "ai": the AI picked the topic and phrased its answer in `language`.
    source "guide": no AI was available (or it failed), so the question was matched
    by its words and the topic's written answer is returned in English.
    answer None: nothing in the guide fits.
    """
    topics = topics_for(account_type)
    if gemini_service.is_configured():
        guide = "\n".join(f"[{t.id}] {t.title}: {t.answer}" for t in topics)
        prompt = gemini_service.load_prompt("help_answer_prompt.txt").format(
            guide=guide,
            calling=BLOCKER_FACT.get(blocker, BLOCKER_FACT[None]) if not is_individual(account_type) else "",
            language=_language_name(language),
            question=question[:500],
        )
        # Asked first of the quickest model; asked again of the strongest when the answer
        # came back in the wrong language (a fast model sometimes copies the English guide).
        for fast in (True, False):
            try:
                raw = await gemini_service.generate_object(prompt, fast=fast)
            except Exception:
                logger.exception("Ask KHOJ: AI answer failed; matching the question by its words instead")
                break
            topic_id = str(raw.get("topic_id") or "none").strip()
            text = str(raw.get("answer") or "").strip()[:MAX_ANSWER]
            # The AI only chooses the topic; anything it names that is not in the guide points nowhere.
            topic = next((t for t in topics if t.id == topic_id), None)
            if text and in_language(text, language):
                return _out(topic, text, "ai")
            if text and not fast and topic:
                # Still not in their language: the written answer, honestly labelled as the English guide.
                return _out(topic, topic.answer, "guide")
    topic = match_topic(question, topics)
    return _out(topic, topic.answer if topic else None, "guide")
