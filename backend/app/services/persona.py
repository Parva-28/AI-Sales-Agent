"""
Seller persona. A workspace sells either as a business (a company with a team) or
as an individual (freelancer / consultant). The persona adapts every AI prompt, so
an individual discovers projects, contracts and roles for their own skills rather
than B2B prospects for a company. It also derives each lead's opportunity type
from the source it came from (no extra column needed).
"""

from typing import Optional


def is_individual(account_type: Optional[str]) -> bool:
    return (account_type or "business") == "individual"


def _pick(account_type: Optional[str], variants: dict[str, str]) -> str:
    return variants["individual" if is_individual(account_type) else "business"]


# ── Business understanding ──

_ANALYSIS_CONTEXT = {
    "business": (
        "You are a B2B go-to-market analyst. A company has shared its website content, documents and a description. "
        "Understand exactly what it sells and who buys it, so an AI sales platform can find prospects that publicly "
        "post requirements for these offerings and call them."
    ),
    "individual": (
        "You are a go-to-market analyst for independent professionals. A freelancer or consultant has shared their "
        "profile: a CV, portfolio, personal website, LinkedIn profile text or a description. Understand exactly which "
        "skills and services this person offers and who hires them, so an AI platform can find clients who publicly "
        "post projects, contracts, roles and requests this person can win."
    ),
}

_ANALYSIS_NOTES = {
    "business": "",
    "individual": """
NOTES FOR AN INDIVIDUAL PROFESSIONAL:
- "company_name" is the person's professional brand, or their own name if they have no brand.
- "industry" is their one-line professional headline, shaped as "<role> — <key tools>, <N> years" (e.g. "Freelance React & Node developer — TypeScript, AWS, 6 years"). Never a bare category like "Software Development" or "IT Services"; name the actual role and stack from the CV.
- "services" are the services the person personally delivers. Keywords are mostly the specific skills, tools and technologies clients name in their posts (e.g. "React", "Next.js", "Power BI"), plus one or two job titles (e.g. "React developer").
- The ICP describes their clients: startups, small and mid-size businesses, agencies, enterprises or private individuals. Use company sizes such as "1-10" or "individuals" where relevant. buyer_titles are the people who hire freelancers (founder, CTO, hiring manager, project manager).
- Search queries must read like a client looking to hire, e.g. "looking for a freelance React developer", "need a Power BI consultant for 3 months", "contract SharePoint developer remote", "hiring part-time data analyst". Mix freelance-marketplace, contract-role and forum phrasing.
- FAQs are what a client asks before hiring: availability, experience, rates, way of working. Answer only from the content.
""",
}


def analysis_context(account_type: Optional[str]) -> str:
    return _pick(account_type, _ANALYSIS_CONTEXT)


def analysis_notes(account_type: Optional[str], seller_name: str = "") -> str:
    notes = _pick(account_type, _ANALYSIS_NOTES)
    if is_individual(account_type) and seller_name:
        notes += (f'- The person registered as "{seller_name}". Use that as company_name unless the content names a '
                  'different professional brand. Never use a generic job title as the name.\n')
    return notes


# ── Lead / opportunity qualification ──

_QUALIFY_INTRO = {
    "business": "You qualify public posts as B2B sales leads for the seller below.",
    "individual": (
        "You qualify public posts as opportunities for the independent professional (freelancer / consultant) below. "
        "An opportunity is any client need this one person could win: a project, a contract, a role or a request for help."
    ),
}

_QUALIFY_SIGNALS = {
    "business": """For EACH post decide whether its author, or the organisation they represent, has a need the seller can fulfil. Relevant signals, strongest first:
1. Explicitly seeking a vendor, partner, consultant, agency or freelancer; issuing an RFP, tender or bid request.
2. Asking a community for help or recommendations with a problem the seller solves. This includes someone running such a project for their organisation who is stuck on exactly the work the seller does (e.g. "our SharePoint migration keeps failing on permissions, any advice?"): mark it relevant with buying_intent 30-55 — they have the need even if they have not yet decided to buy. A student, hobbyist or a general how-to question with no organisation behind it is NOT relevant.
3. Hiring for the exact skill the seller provides (a weaker signal — the company may prefer outsourcing).
Mark NOT relevant: people looking for jobs, news, tutorials, opinions, and needs unrelated to the seller's offerings.
Mark NOT relevant with particular care: any page or post OFFERING the service rather than seeking it. A competitor's service page, an agency advertising itself, a consultancy's "our SharePoint migration experts can help you" page, a directory listing vendors, and a tool vendor's marketing are all NOT relevant, however closely the wording matches the seller's offering. The test: the author must describe a need of THEIR OWN. If the author is selling the same kind of work as the seller, mark it not relevant.""",
    "individual": """For EACH post decide whether it is an opportunity this person could win with their own skills. Relevant signals, strongest first:
1. A freelance project, gig or contract, or a request for a freelancer, consultant or contractor with the person's skills.
2. A job or contract role for the person's exact skills. Remote, contract, part-time and freelance-friendly roles are strongest; the person can apply, or pitch to deliver the work as a contractor.
3. A tender or bid small enough for an individual or sole trader to deliver.
4. Someone asking a community for help or recommendations with a problem the person solves.
Mark NOT relevant: people advertising their own services or looking for work themselves, news, tutorials, opinions, roles needing skills the person does not offer, and needs clearly too large for one person (e.g. multi-year enterprise outsourcing).
When scoring icp_match, judge fit with the person's skills and seniority; company size matters only if the profile names it.""",
}


def qualify_intro(account_type: Optional[str]) -> str:
    return _pick(account_type, _QUALIFY_INTRO)


def qualify_signals(account_type: Optional[str]) -> str:
    return _pick(account_type, _QUALIFY_SIGNALS)


# ── Outreach approach ──

_APPROACH_CONTEXT = {
    "business": "You are an AI sales strategist that generates consultative outreach approaches for B2B sales.",
    "individual": (
        "You are an AI coach for an independent professional (freelancer / consultant) who wants to win the "
        "opportunity below. The opening message is a short first-person pitch or proposal note they can send or say, "
        "referencing the client's exact need and their relevant experience. Questions help them scope the work "
        "(deliverables, timeline, budget or rate, who decides). Objections are the ones clients raise about hiring a "
        "freelancer (availability, rate, reliability, experience), each with brief handling."
    ),
}


def approach_context(account_type: Optional[str]) -> str:
    return _pick(account_type, _APPROACH_CONTEXT)


# ── Voice agent ──

def handoff_party(account_type: Optional[str], seller_name: str, person: Optional[str] = None) -> str:
    """Who follows up once the AI hands a prospect over: the named person when the
    workspace gave one ("Parva from Futurrizon"), otherwise the team."""
    if is_individual(account_type):
        return person or seller_name
    return f"{person} from {seller_name}" if person else f"a team member from {seller_name}"


def signoff(account_type: Optional[str], seller_name: str) -> str:
    return seller_name if is_individual(account_type) else f"the {seller_name} team"


def default_objective(account_type: Optional[str], seller_name: str) -> str:
    if is_individual(account_type):
        return f"Qualify the client's need, timeline and budget, and book a call with {seller_name}."
    return "Qualify the prospect's need, timeline, budget and decision process, and book a meeting with our team."


# ── Opportunity type (derived from the connector's platform label) ──

# type -> lower-case substring of Lead.source_platform. Anything else discovered is a public post.
OPPORTUNITY_PATTERNS: dict[str, str] = {
    "tender": "tender",
    "project": "freelancer.com",
    "job": "(job board)",
}
OPPORTUNITY_TYPES = ("tender", "project", "job", "post")


def opportunity_type(source_platform: Optional[str], origin: Optional[str]) -> Optional[str]:
    if origin != "discovered":
        return None
    platform = (source_platform or "").lower()
    for kind, needle in OPPORTUNITY_PATTERNS.items():
        if needle in platform:
            return kind
    return "post"

