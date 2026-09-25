"""
Resend adapter.

Outbound goes to the REST API; inbound replies and delivery events arrive as
Svix-signed webhooks. Signature verification is done here rather than in the
router so a second provider cannot accidentally be wired up without it.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import re
import time
from datetime import datetime, timezone
from typing import Any, Optional

import httpx

from app.config import settings
from app.services.email.base import (DeliveryEvent, EmailError, InboundEmail, OutboundEmail, SendResult)

logger = logging.getLogger(__name__)

API_URL = "https://api.resend.com/emails"
TIMEOUT = 20.0
# Reject a replayed webhook older than this even if the signature is valid.
SIGNATURE_TOLERANCE_SECONDS = 5 * 60

# Resend event names -> our delivery vocabulary.
EVENT_STATUS = {
    "email.delivered": "delivered",
    "email.bounced": "bounced",
    "email.complained": "complained",
    "email.delivery_delayed": "",   # transient; nothing to record
    "email.sent": "",               # we already know, the API call returned
}


def _parse_time(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def _addr(value: Any) -> str:
    """Resend gives an address, a list, or a display-name form. Normalise it."""
    if isinstance(value, list):
        value = value[0] if value else ""
    if isinstance(value, dict):
        value = value.get("email") or value.get("address") or ""
    text = str(value or "").strip()
    if "<" in text and ">" in text:
        text = text[text.index("<") + 1:text.index(">")]
    return text.strip().lower()


def _header_map(value: Any) -> dict[str, str]:
    """Headers arrive as a list of {name, value} pairs or as a plain mapping."""
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    return {str(h.get("name", "")): str(h.get("value", ""))
            for h in (value or []) if isinstance(h, dict)}


def _refusal_reason(response: httpx.Response) -> str:
    """Resend's own explanation for a refused send, without any address in it:
    the workspace sees this, and the test-sender refusal names the account owner."""
    try:
        reason = str(response.json().get("message") or "")
    except ValueError:
        reason = response.text
    reason = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[address]", reason).strip()
    return reason[:200] or f"HTTP {response.status_code}"


class ResendProvider:
    name = "resend"

    def configured(self) -> bool:
        return bool(settings.resend_api_key and settings.resend_from_email)

    async def send(self, message: OutboundEmail) -> SendResult:
        if not self.configured():
            raise EmailError("Email provider is not configured", retryable=False)

        sender = (f"{message.from_name} <{message.from_email}>"
                  if message.from_name else message.from_email)
        headers: dict[str, str] = dict(message.headers or {})
        # Threading is carried in the standard headers so the prospect's client
        # keeps the follow-up in the same conversation.
        if message.in_reply_to:
            headers["In-Reply-To"] = message.in_reply_to
        if message.references:
            headers["References"] = " ".join(message.references)

        payload: dict[str, Any] = {
            "from": sender,
            "to": [message.to_email],
            "subject": message.subject,
            "text": message.body_text,
        }
        if message.reply_to:
            payload["reply_to"] = message.reply_to
        if headers:
            payload["headers"] = headers

        request_headers = {"Authorization": f"Bearer {settings.resend_api_key}",
                           "Content-Type": "application/json"}
        if message.idempotency_key:
            # Resend deduplicates on this, so our own retry cannot double-send.
            request_headers["Idempotency-Key"] = message.idempotency_key

        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                response = await client.post(API_URL, json=payload, headers=request_headers)
        except httpx.HTTPError as exc:
            raise EmailError(f"Could not reach the email provider ({type(exc).__name__})") from exc

        if response.status_code in (401, 403):
            # 403 also covers a sender whose domain is not verified, and the test
            # sender writing to anyone but the account owner, so pass the reason on.
            raise EmailError(f"The email provider refused the send: {_refusal_reason(response)}", retryable=False)
        if response.status_code == 422:
            raise EmailError(f"The provider rejected the message: {response.text[:200]}", retryable=False)
        if response.status_code == 429:
            raise EmailError("Rate limited by the email provider", retryable=True)
        if response.status_code >= 400:
            raise EmailError(f"Email provider returned {response.status_code}: {response.text[:200]}",
                             retryable=response.status_code >= 500)

        body = response.json() if response.content else {}
        provider_id = str(body.get("id") or "")
        if not provider_id:
            raise EmailError("The email provider did not return a message id")
        return SendResult(provider_message_id=provider_id, message_id=str(body.get("message_id") or ""))

    # ── Webhooks ──────────────────────────────────────────────────────────────

    def verify_webhook(self, headers: dict[str, str], body: bytes) -> bool:
        """Svix signature check: id, timestamp and body, HMAC-SHA256, base64.

        Returns False rather than raising, so the router answers one way for
        every kind of bad request and reveals nothing about why.
        """
        secret = settings.resend_webhook_secret
        if not secret:
            # Unsigned requests are accepted only in debug, matching how the
            # Twilio webhooks behave for local development.
            return bool(settings.debug)

        lower = {k.lower(): v for k, v in headers.items()}
        msg_id = lower.get("svix-id") or lower.get("webhook-id") or ""
        timestamp = lower.get("svix-timestamp") or lower.get("webhook-timestamp") or ""
        signature_header = lower.get("svix-signature") or lower.get("webhook-signature") or ""
        if not (msg_id and timestamp and signature_header):
            return False

        try:
            age = abs(time.time() - int(timestamp))
        except ValueError:
            return False
        if age > SIGNATURE_TOLERANCE_SECONDS:
            return False

        key = secret.split("_", 1)[1] if secret.startswith("whsec_") else secret
        try:
            secret_bytes = base64.b64decode(key)
        except Exception:
            return False

        signed = f"{msg_id}.{timestamp}.".encode() + body
        expected = base64.b64encode(hmac.new(secret_bytes, signed, hashlib.sha256).digest()).decode()
        # The header carries space-separated "v1,<sig>" entries.
        for part in signature_header.split():
            _, _, candidate = part.partition(",")
            if candidate and hmac.compare_digest(candidate, expected):
                return True
        return False

    def parse_inbound(self, payload: dict[str, Any]) -> Optional[InboundEmail]:
        if payload.get("type") not in ("email.received", "email.inbound"):
            return None
        data = payload.get("data") or {}
        headers = _header_map(data.get("headers"))
        lower = {k.lower(): v for k, v in headers.items()}
        references = [r for r in (lower.get("references", "") or "").split() if r]
        return InboundEmail(
            from_email=_addr(data.get("from")),
            to_email=_addr(data.get("to")),
            subject=str(data.get("subject") or ""),
            body_text=str(data.get("text") or data.get("html") or ""),
            message_id=str(lower.get("message-id") or data.get("message_id") or ""),
            in_reply_to=str(lower.get("in-reply-to") or ""),
            references=references,
            provider_message_id=str(data.get("email_id") or data.get("id") or ""),
            received_at=_parse_time(payload.get("created_at") or data.get("created_at")),
            headers=headers,
            raw=payload,
        )

    async def complete_inbound(self, message: InboundEmail) -> InboundEmail:
        """Resend's email.received webhook carries metadata only. The body and the
        headers come from the Receiving API, and without them no reply can be read."""
        if message.body_text or not message.provider_message_id or not self.configured():
            return message
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                response = await client.get(f"{API_URL}/receiving/{message.provider_message_id}",
                                            headers={"Authorization": f"Bearer {settings.resend_api_key}"})
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Could not fetch received email %s: %s", message.provider_message_id, type(exc).__name__)
            return message

        headers = _header_map(data.get("headers"))
        lower = {k.lower(): v for k, v in headers.items()}
        message.body_text = str(data.get("text") or data.get("html") or "")
        message.headers = {**message.headers, **headers}
        message.message_id = message.message_id or str(lower.get("message-id") or data.get("message_id") or "")
        message.in_reply_to = message.in_reply_to or str(lower.get("in-reply-to") or "")
        if not message.references:
            message.references = [r for r in str(lower.get("references") or "").split() if r]
        return message

    def parse_event(self, payload: dict[str, Any]) -> Optional[DeliveryEvent]:
        kind = str(payload.get("type") or "")
        if kind not in EVENT_STATUS:
            return None
        status = EVENT_STATUS[kind]
        if not status:
            return None
        data = payload.get("data") or {}
        bounce = data.get("bounce") or {}
        reason = str(bounce.get("message") or bounce.get("subType") or data.get("reason") or "")
        return DeliveryEvent(
            provider_message_id=str(data.get("email_id") or data.get("id") or ""),
            status=status,
            reason=reason[:300],
            at=_parse_time(payload.get("created_at") or data.get("created_at")),
            raw=payload,
        )
