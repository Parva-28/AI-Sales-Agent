"""
Stopping the voice agent from promising what the business never approved.

The prompt already tells the model to state only approved facts. This is the
backstop for when it does not: each sentence of a reply is checked, before it
is spoken, against the same claim patterns that guard the recovery emails
(percentages, discounts, guarantees, certifications, prices). A sentence that
makes such a claim is spoken only when the claim is in the business's approved
knowledge; otherwise it is dropped and the agent says it cannot promise that.

It is a regular-expression pass over one short reply, so it costs no model call
and no measurable time on a live turn. If anything in it fails, the reply goes
out unchanged: a guard must never be the reason a call breaks.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

# Claims the AI must never make on a client's behalf unless the client approved
# them. Recovery emails and FAQ answers use this list too (recovery_email).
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

# Sentence ends in the scripts the agent speaks: Latin, Devanagari danda, and the
# full stops of other Indic scripts that use the Latin one.
_SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")

# Said in place of what was dropped. It declines the promise rather than inventing
# a softer one, which is also the honest answer to "give me 50% off".
CONFIRM_LINE = {
    "en": "I can't promise that on this call. Let me check with our team and get back to you.",
    "hi": "मैं इस कॉल पर इसका वादा नहीं कर सकता। मैं अपनी टीम से पक्का करके आपको बताता हूँ।",
    "gu": "હું આ કૉલ પર તેનું વચન આપી શકતો નથી. હું અમારી ટીમ સાથે ખાતરી કરીને તમને જણાવીશ.",
}


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _supported(sentence: str, knowledge: str) -> bool:
    """True when every claim the sentence makes appears in the approved knowledge."""
    for pattern in _FORBIDDEN_RE:
        for match in pattern.finditer(sentence):
            if _normal(match.group(0)) not in knowledge:
                return False
    # A price or percentage is only as true as its number: "₹999" is approved,
    # "₹499" is not, though both match the same pattern.
    return all(n in knowledge for n in _NUMBER.findall(sentence))


def _claims(sentence: str) -> bool:
    return any(p.search(sentence) for p in _FORBIDDEN_RE)


def guard(reply: str, language: str, knowledge: str) -> tuple[str, str, list[str]]:
    """(reply to speak, its language, sentences blocked). Unchanged when nothing is blocked."""
    try:
        known = _normal(knowledge)
        sentences = [s for s in _SENTENCE_END.split(reply.strip()) if s.strip()]
        blocked = [s for s in sentences if _claims(s) and not _supported(s, known)]
        if not blocked:
            return reply, language, []
        kept = " ".join(s for s in sentences if s not in blocked)
        base = (language or "en").split("-")[0]
        line = CONFIRM_LINE.get(base)
        if line:
            # The line takes the place of the first dropped sentence, so the reply
            # still ends on the agent's question rather than on the refusal.
            out: list[str] = []
            for s in sentences:
                if s not in blocked:
                    out.append(s)
                elif line not in out:
                    out.append(line)
            return " ".join(out), language, blocked
        if kept:
            # No scripted line in this language, and an English one must not be read
            # in this language's voice: say what remains.
            return kept, language, blocked
        return CONFIRM_LINE["en"], "en", blocked
    except Exception:
        logger.exception("Claim guard failed; the reply is spoken unchecked")
        return reply, language, []


def guard_sentences(reply: str, language: str, knowledge: str) -> tuple[list[str], str, list[str]]:
    """(sentences to speak, their language, sentences blocked), each checked on its own.

    For a reply that is sent to be spoken one sentence at a time. One refusal stands for
    every sentence dropped, and an English one is used only when nothing else is left to
    say: it must not be read out in the middle of another language.
    """
    spoken: list[str] = []
    blocked: list[str] = []
    english_refusal = ""
    for sentence in (s.strip() for s in _SENTENCE_END.split(reply.strip()) if s.strip()):
        text, text_language, dropped = guard(sentence, language, knowledge)
        blocked += dropped
        if dropped and text_language != language:
            english_refusal = text
        elif not (dropped and text in spoken):
            spoken.append(text)
    if not spoken and english_refusal:
        return [english_refusal], "en", blocked
    return spoken, language, blocked


def approved_knowledge(*parts: Optional[str]) -> str:
    return "\n".join(p for p in parts if p)
