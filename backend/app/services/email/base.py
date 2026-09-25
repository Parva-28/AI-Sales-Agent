"""
The email contract the rest of the platform codes against.

Recovery logic never talks to a vendor directly. It builds an `OutboundEmail`,
hands it to whichever provider is configured, and reads back a `SendResult`;
inbound mail and delivery events arrive as `InboundEmail` and `DeliveryEvent`
whatever the vendor's own payload looks like. Swapping Resend for SendGrid, or
letting a tenant send through their own mailbox, is then a new adapter rather
than a change to the workflow.

Threading is expressed in RFC 5322 terms — Message-ID, In-Reply-To, References —
because that is what every provider and every mail client actually understands.
A vendor thread id, where one exists, is carried in `provider_thread_id` but
nothing depends on it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional, Protocol


class EmailError(Exception):
    """A send failed. The message is short enough to show in the workspace."""

    def __init__(self, message: str, *, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


@dataclass
class OutboundEmail:
    to_email: str
    subject: str
    body_text: str
    from_email: str
    from_name: str = ""
    reply_to: str = ""
    # Threading: set both to keep a follow-up inside the same conversation.
    in_reply_to: Optional[str] = None
    references: list[str] = field(default_factory=list)
    # Passed to the provider so a retried request is not delivered twice.
    idempotency_key: Optional[str] = None
    headers: dict[str, str] = field(default_factory=dict)


@dataclass
class SendResult:
    provider_message_id: str
    message_id: str = ""          # RFC 5322 Message-ID, when the provider returns one
    provider_thread_id: str = ""


@dataclass
class InboundEmail:
    """A reply from a prospect, normalised out of a provider webhook."""

    from_email: str
    to_email: str
    subject: str
    body_text: str
    message_id: str = ""
    in_reply_to: str = ""
    references: list[str] = field(default_factory=list)
    provider_message_id: str = ""
    received_at: Optional[datetime] = None
    # Raw provider headers, used to spot vacation autoresponders (RFC 3834).
    headers: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class DeliveryEvent:
    """A delivery, bounce or complaint notification for a message we sent."""

    provider_message_id: str
    # delivered | bounced | complained | failed
    status: str
    reason: str = ""
    at: Optional[datetime] = None
    raw: dict[str, Any] = field(default_factory=dict)


class EmailProvider(Protocol):
    """What an adapter must implement. Keep it this small."""

    name: str

    def configured(self) -> bool:
        ...

    async def send(self, message: OutboundEmail) -> SendResult:
        """Deliver one message, or raise EmailError."""
        ...

    def verify_webhook(self, headers: dict[str, str], body: bytes) -> bool:
        """Whether this request genuinely came from the provider."""
        ...

    def parse_inbound(self, payload: dict[str, Any]) -> Optional[InboundEmail]:
        """Pull a prospect reply out of a webhook body, or None if it is not one."""
        ...

    async def complete_inbound(self, message: InboundEmail) -> InboundEmail:
        """Fill in what the webhook left out (body, headers), or return it as it is."""
        ...

    def parse_event(self, payload: dict[str, Any]) -> Optional[DeliveryEvent]:
        """Pull a delivery/bounce event out of a webhook body, or None."""
        ...


def strip_quoted_reply(body: str) -> str:
    """Drop the quoted history so the classifier reads only what was just written.

    Mail clients quote differently, so this is deliberately forgiving: cut at the
    first marker that is unambiguous, and otherwise leave the text alone. Getting
    this wrong by keeping too much is recoverable; cutting real content is not.
    """
    if not body:
        return ""
    lines = body.replace("\r\n", "\n").split("\n")
    cut = len(lines)
    for i, raw in enumerate(lines):
        line = raw.strip()
        lowered = line.lower()
        if line.startswith(">") and i > 0:
            cut = i
            break
        if lowered.startswith(("-----original message-----", "________________________________")):
            cut = i
            break
        # "On <date> <someone> wrote:" — the near-universal reply header.
        if lowered.startswith("on ") and lowered.rstrip().endswith("wrote:"):
            cut = i
            break
        if lowered in ("--", "sent from my iphone", "sent from my android"):
            cut = i
            break
        if lowered.startswith("from: ") and i > 0:
            cut = i
            break
    return "\n".join(lines[:cut]).strip()


def is_auto_response(headers: dict[str, str], subject: str, body: str) -> bool:
    """Whether this is a vacation responder rather than a person replying.

    Header checks come first because RFC 3834 exists precisely so software can
    tell; the wording check is only a fallback for senders that ignore it.
    """
    lower = {k.lower(): (v or "") for k, v in (headers or {}).items()}
    if lower.get("auto-submitted", "").lower() not in ("", "no"):
        return True
    if lower.get("x-autoreply") or lower.get("x-autorespond"):
        return True
    if lower.get("precedence", "").lower() in ("auto_reply", "bulk", "junk"):
        return True
    if lower.get("x-auto-response-suppress"):
        return True
    text = f"{subject}\n{body}".lower()
    phrases = ("out of office", "out of the office", "auto-reply", "autoreply",
               "automatic reply", "on annual leave", "on vacation", "away from my desk",
               "parental leave", "i am currently away", "currently out of")
    return any(p in text for p in phrases)
