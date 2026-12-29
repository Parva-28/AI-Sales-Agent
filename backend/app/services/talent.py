"""
The talent side of the marketplace: an individual's public "open to work"
profile, AI matching of people to a company's role, and the personal AI agent
that answers a company's questions on the individual's behalf.

Everything the agent says is grounded in the individual's own profile and CV —
it never invents experience, rates or availability.
"""

import logging
from typing import Any, Optional

from app.models.db_models import BusinessProfile, TalentProfile
from app.services import ai_disclosure
from app.services.gemini_service import ensure_str_list, gemini_service
from app.services.languages import get_language, language_note
from app.services.scoring import clamp

logger = logging.getLogger(__name__)

MAX_AGENT_TURNS = 14
MAX_RANKED = 12
# What the company is told before a meeting is confirmed.
WEIGHTS = {"skills": 0.5, "experience": 0.3, "availability": 0.2}

AVAILABILITY_LABELS = {
    "available": "Available now",
    "open": "Open to offers",
    "unavailable": "Not looking right now",
}
ENGAGEMENT_LABELS = {
    "full_time": "Full-time",
    "part_time": "Part-time",
    "contract": "Contract",
    "freelance": "Freelance",
}


def seed_from_business(talent: TalentProfile, profile: Optional[BusinessProfile]) -> None:
    """Prefill an empty talent profile from the CV/profile the AI already analysed."""
    if not profile:
        return
    if not talent.headline:
        talent.headline = (profile.industry or "").strip()[:200]
    if not talent.summary:
        talent.summary = (profile.description or "").strip()
    if not talent.skills:
        skills: list[str] = []
        for service in profile.services or []:
            skills.extend(ensure_str_list(service.get("keywords")))
        seen, unique = set(), []
        for s in skills:
            key = s.lower().strip()
            if key and key not in seen:
                seen.add(key)
                unique.append(s.strip())
        talent.skills = unique[:20]
    if not talent.role_titles:
        talent.role_titles = [s.get("name", "").strip() for s in (profile.services or []) if s.get("name")][:8]
    if not talent.locations and profile.location:
        talent.locations = [profile.location]
    if not talent.resume_context:
        talent.resume_context = (profile.raw_context or "")[:4000]


def weighted_fit(skills: int, experience: int, availability: int) -> int:
    return clamp(skills * WEIGHTS["skills"] + experience * WEIGHTS["experience"] + availability * WEIGHTS["availability"])


def profile_line(index: int, t: TalentProfile) -> str:
    return (
        f"{index} | {t.headline or '(no headline)'} | skills: {', '.join(t.skills or []) or 'not listed'} | "
        f"roles: {', '.join(t.role_titles or []) or 'not listed'} | {t.years_experience or 0} years"
        f"{' ' + t.seniority if t.seniority else ''} | {AVAILABILITY_LABELS.get(t.availability, t.availability)}"
        f"{' ' + str(t.hours_per_week) + 'h/week' if t.hours_per_week else ''} | "
        f"open to: {', '.join(ENGAGEMENT_LABELS.get(e, e) for e in (t.engagement or [])) or 'not stated'} | "
        f"{', '.join(t.locations or []) or 'location not stated'}{', remote OK' if t.remote_ok else ''}"
        f"\n    summary: {(t.summary or '')[:400]}"
    )


async def rank_candidates(
    role_title: str,
    role_description: str,
    company_name: str,
    company_description: str,
    candidates: list[TalentProfile],
) -> dict[str, dict[str, Any]]:
    """Score candidates against a role. Returns {talent_profile_id: {...}}; empty when the AI is unavailable."""
    if not candidates or not gemini_service.is_configured():
        return {}
    shortlist = candidates[:MAX_RANKED]
    prompt = gemini_service.load_prompt("talent_match_prompt.txt").format(
        role_title=role_title or "(not stated)",
        role_description=role_description or "(not stated)",
        company_name=company_name or "(not stated)",
        company_description=(company_description or "")[:1200] or "(not stated)",
        candidates="\n".join(profile_line(i, t) for i, t in enumerate(shortlist)),
    )
    try:
        raw = await gemini_service.generate_json(prompt)
    except Exception as e:
        logger.warning("Talent ranking failed: %s", e)
        return {}
    results = raw.get("results") if isinstance(raw, dict) else raw
    out: dict[str, dict[str, Any]] = {}
    for r in results if isinstance(results, list) else []:
        if not isinstance(r, dict):
            continue
        idx = r.get("index")
        if not isinstance(idx, int) or not 0 <= idx < len(shortlist):
            continue
        skills = clamp(r.get("skills_match") or 0)
        experience = clamp(r.get("experience_match") or 0)
        availability = clamp(r.get("availability_match") or 0)
        out[shortlist[idx].id] = {
            "skills": skills,
            "experience": experience,
            "availability": availability,
            "total": weighted_fit(skills, experience, availability),
            "reasoning": (r.get("reasoning") or "").strip(),
            "evidence": ensure_str_list(r.get("evidence"))[:3],
            "gaps": ensure_str_list(r.get("gaps"))[:5],
        }
    return out


def _agent_facts(t: TalentProfile, talent_name: str) -> dict[str, str]:
    return {
        "talent_name": talent_name,
        "headline": t.headline or "(not stated)",
        "summary": t.summary or "(not stated)",
        "skills": ", ".join(t.skills or []) or "(not listed)",
        "role_titles": ", ".join(t.role_titles or []) or "(not listed)",
        "years_experience": str(t.years_experience or 0),
        "seniority": f", {t.seniority}" if t.seniority else "",
        "engagement": ", ".join(ENGAGEMENT_LABELS.get(e, e) for e in (t.engagement or [])) or "(not stated)",
        "availability": AVAILABILITY_LABELS.get(t.availability, t.availability),
        "hours": f", about {t.hours_per_week} hours a week" if t.hours_per_week else "",
        "notice": f", notice period {t.notice_period}" if t.notice_period else "",
        "rate": t.rate_expectation or "(not stated — they will confirm)",
        "locations": ", ".join(t.locations or []) or "(not stated)",
        "remote": ", open to remote work" if t.remote_ok else "",
        "languages": ", ".join(t.languages or []) or "(not stated)",
        "resume_context": (t.resume_context or "(nothing further)")[:3000],
    }


AGENT_INSTRUCTIONS = {
    "opening": (
        "Deliver the opening line: greet them, say you are {talent_name}'s AI agent, say in one line what "
        "{talent_name} does, and ask what the role needs."
    ),
    "reply": (
        "Answer the LAST thing they said, using the facts above. You have already introduced yourself — do not "
        "greet them again, do not repeat your introduction, and do not restate {talent_name}'s background unless "
        "they asked for it. If they asked a question, answer that question first."
    ),
    "wrap_up": "The conversation has run long. Sum up the fit in one line, propose a meeting, and close.",
}


async def agent_turn(
    talent: TalentProfile,
    talent_name: str,
    agent_name: str,
    company_name: str,
    role_title: str,
    role_description: str,
    transcript: list[dict[str, Any]],
    language: str = "en",
    mode: str = "reply",
) -> dict[str, Any]:
    lang = get_language(language)
    lines = "\n".join(
        f"{agent_name if t.get('speaker') == 'agent' else company_name}: {t.get('text', '')}" for t in transcript
    ) or "(the conversation has just started)"
    prompt = gemini_service.load_prompt("talent_agent_prompt.txt").format(
        agent_name=agent_name,
        company_name=company_name or "the company",
        role_title=role_title or "(role not stated)",
        role_description=(role_description or "(no description given)")[:1500],
        transcript=lines,
        turn_instruction=AGENT_INSTRUCTIONS.get(mode, AGENT_INSTRUCTIONS["reply"]).format(talent_name=talent_name),
        language_name=lang["name"],
        language_note=language_note(language),
        **_agent_facts(talent, talent_name),
    )
    try:
        raw = await gemini_service.generate_object(prompt)
    except Exception:
        logger.exception("Talent agent turn failed")
        raw = {}
    reply = (raw.get("reply") or "").strip()
    intent = (raw.get("intent") or "continue").strip().lower()
    if intent not in {"continue", "interested", "meeting", "not_a_fit", "end"}:
        intent = "continue"
    if not reply:
        reply = (
            f"Hello, I'm {agent_name}, {talent_name}'s AI agent. What does the role need?"
            if mode == "opening"
            else "Sorry, could you say that again?"
        )
    if mode == "opening":
        reply = ai_disclosure.ensure(reply, language, agent_name, talent_name)
    if mode == "wrap_up" and intent == "continue":
        intent = "end"
    return {"reply": reply, "intent": intent, "is_objection": bool(raw.get("is_objection"))}


async def summarize_session(
    company_name: str, talent_name: str, role_title: str, transcript: list[dict[str, Any]]
) -> dict[str, Any]:
    lines = "\n".join(
        f"{'Agent' if t.get('speaker') == 'agent' else company_name}: {t.get('text', '')}" for t in transcript
    )
    prompt = gemini_service.load_prompt("talent_session_summary_prompt.txt").format(
        company_name=company_name or "the company",
        talent_name=talent_name,
        role_title=role_title or "(not stated)",
        transcript=lines[:10000] or "(no conversation)",
    )
    try:
        raw = await gemini_service.generate_object(prompt)
    except Exception:
        logger.exception("Talent session summary failed")
        return {}
    interest = (raw.get("company_interest") or "medium").strip().lower()
    return {
        "summary": (raw.get("summary") or "").strip(),
        "company_interest": interest if interest in {"high", "medium", "low", "none"} else "medium",
        "questions_asked": ensure_str_list(raw.get("questions_asked"))[:10],
        "open_points": ensure_str_list(raw.get("open_points"))[:10],
        "next_step": (raw.get("next_step") or "").strip(),
    }
