"""
SMSGate Cloud client (https://sms-gate.app): text messages sent through an
Android phone's own SIM, relayed by the SMSGate cloud server.

Backend only. The username and password are HTTP Basic credentials: they are
never put in a log line, an exception message or an API response. Errors carry
the gateway's own short message and a plain explanation instead.

Written against the SMSGate 3rd-party API v1 (OpenAPI 1.76): POST /messages to
enqueue, GET /messages/{id} for its state, GET /devices for the phones, and
/webhooks to register where replies go. The message id is ours, so a submission
retried after a lost response is refused as a duplicate (409) rather than
texting twice.

Replies. In Cloud mode SMSGate has no inbox to read ("The /inbox endpoints group
is only available in the Local Server Mode"). A reply reaches us only when the
phone itself POSTs a `sms:received` webhook, signed with HMAC-SHA256 over the
raw body followed by the X-Timestamp value, hex-encoded in X-Signature, using
the key in the app's Settings -> Webhooks -> Signing Key.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from dataclasses import dataclass
from typing import Any, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 15

# The gateway's processing states, normalised to the five the product shows.
# Cancelling is a request in flight, not a state worth showing.
_STATE_MAP = {
    "pending": "queued",
    "processed": "processed",
    "sent": "sent",
    "delivered": "delivered",
    "failed": "failed",
    "cancelled": "failed",
}
# Delivery status only moves forward. delivered and failed are both final.
RANK = {"queued": 0, "processed": 1, "sent": 2, "delivered": 3, "failed": 3}
FINAL = {"delivered", "failed"}


class SmsGatewayError(Exception):
    """A request to the gateway did not succeed.

    `retryable` says whether trying the same request later can work: an offline
    phone or a server hiccup can; a rejected password or an invalid number
    cannot, and retrying those only delays telling a person.
    """

    def __init__(self, message: str, *, retryable: bool, status: int = 0):
        super().__init__(message)
        self.retryable = retryable
        self.status = status


@dataclass
class GatewayState:
    provider_id: str
    raw_state: str       # the gateway's own word, e.g. "Pending"
    status: Optional[str]  # normalised, or None when it says nothing new
    error: str = ""      # the recipient's failure reason, when it failed


def normalize_state(raw: Optional[str]) -> Optional[str]:
    return _STATE_MAP.get((raw or "").strip().lower())


def advance(current: Optional[str], new: Optional[str]) -> str:
    """The later of two statuses. An older report never overwrites a newer one."""
    current = current or "queued"
    if not new or current in FINAL:
        return current
    return new if RANK.get(new, -1) > RANK.get(current, -1) else current


def explain_failure(error: str) -> str:
    """Say why a phone could not send, in words a user can act on.

    The recipient error is Android's own result code or the gateway's reason.
    The raw text is kept at the end so nothing is lost in translation.
    """
    raw = (error or "").strip()
    text = raw.lower()
    if "no_service" in text or "no service" in text:
        hint = "The gateway phone has no mobile service — the SIM may be inactive or out of signal."
    elif "radio_off" in text or "radio off" in text or "airplane" in text:
        hint = "The gateway phone's mobile radio is off (airplane mode?)."
    elif "permission" in text or "denied" in text:
        hint = "The SMS Gate app does not have permission to send SMS on the phone."
    elif "limit" in text:
        hint = "The gateway phone hit its sending limit."
    elif "ttl" in text or "expired" in text or "timeout" in text:
        hint = "The gateway phone did not send it before it expired — it was probably offline."
    elif "generic" in text:
        hint = "The phone's SIM refused to send it (check balance, SMS plan and signal)."
    elif "null_pdu" in text or "invalid" in text:
        hint = "The phone could not encode the message for this number."
    else:
        hint = "The gateway phone reported that the SMS failed."
    return f"{hint} ({raw})" if raw else hint


def configured() -> bool:
    return settings.sms_configured


def _base() -> str:
    return settings.smsgate_base_url.rstrip("/")


def _auth() -> httpx.BasicAuth:
    return httpx.BasicAuth(settings.smsgate_username, settings.smsgate_password)


def _gateway_message(response: httpx.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return ""
    if isinstance(data, dict):
        return str(data.get("message") or "")[:200]
    return ""


def _raise_for(response: httpx.Response) -> None:
    status = response.status_code
    said = _gateway_message(response)
    suffix = f" SMSGate said: {said}" if said else ""
    if status == 401:
        raise SmsGatewayError("SMSGate rejected the username or password." + suffix, retryable=False, status=status)
    if status == 403:
        raise SmsGatewayError("SMSGate refused this account or device." + suffix, retryable=False, status=status)
    if status == 400:
        raise SmsGatewayError("SMSGate refused the message (check the phone number)." + suffix,
                              retryable=False, status=status)
    if status == 503:
        raise SmsGatewayError("The Android gateway phone is offline or its queue is full." + suffix,
                              retryable=True, status=status)
    if status == 429:
        raise SmsGatewayError("SMSGate is rate limiting requests." + suffix, retryable=True, status=status)
    if status >= 500:
        raise SmsGatewayError(f"SMSGate had a server error ({status})." + suffix, retryable=True, status=status)
    raise SmsGatewayError(f"SMSGate answered {status}." + suffix, retryable=False, status=status)


def _parse_state(data: dict[str, Any], fallback_id: str) -> GatewayState:
    recipients = data.get("recipients") or []
    first = recipients[0] if recipients and isinstance(recipients[0], dict) else {}
    # One recipient per message, so its own state is the precise one.
    raw = str(first.get("state") or data.get("state") or "")
    return GatewayState(provider_id=str(data.get("id") or fallback_id), raw_state=raw,
                        status=normalize_state(raw), error=str(first.get("error") or ""))


async def _request(method: str, path: str, **kwargs) -> httpx.Response:
    if not configured():
        raise SmsGatewayError("Text messages are not set up (SMSGATE_* settings).", retryable=False)
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            return await client.request(method, f"{_base()}{path}", auth=_auth(), **kwargs)
    except httpx.HTTPError as exc:
        # The exception text can include the URL but never the credentials,
        # which travel in a header. Only its type is kept regardless.
        raise SmsGatewayError(f"Could not reach SMSGate ({type(exc).__name__}).", retryable=True) from exc


async def get_state(provider_id: str) -> GatewayState:
    response = await _request("GET", f"/messages/{provider_id}")
    if response.status_code == 404:
        raise SmsGatewayError("SMSGate has no record of this message.", retryable=False, status=404)
    if response.status_code != 200:
        _raise_for(response)
    return _parse_state(response.json(), provider_id)


async def send(message_id: str, phone: str, text: str) -> GatewayState:
    """Enqueue one SMS under our own id. Safe to call again with the same id."""
    body: dict[str, Any] = {
        "id": message_id,
        "textMessage": {"text": text},
        "phoneNumbers": [phone],
        "withDeliveryReport": True,
        "ttl": max(5, settings.smsgate_ttl_seconds),
    }
    if settings.smsgate_device_id:
        body["deviceId"] = settings.smsgate_device_id
    if settings.smsgate_sim_number:
        body["simNumber"] = settings.smsgate_sim_number
    response = await _request("POST", "/messages", json=body)
    if response.status_code == 409:
        # Already enqueued by an earlier attempt whose response we never saw.
        return await get_state(message_id)
    if response.status_code not in (200, 201, 202):
        _raise_for(response)
    return _parse_state(response.json(), message_id)


async def devices() -> list[dict[str, Any]]:
    """The registered phones and when each was last seen, for diagnosing an offline gateway."""
    response = await _request("GET", "/devices")
    if response.status_code != 200:
        _raise_for(response)
    data = response.json()
    return [d for d in data if isinstance(d, dict) and not d.get("deletedAt")] if isinstance(data, list) else []


WEBHOOK_ID = "khoj-sms-received"
WEBHOOK_MAX_AGE_SECONDS = 300


def verify_webhook(body: bytes, timestamp: str, signature: str, now: Optional[float] = None) -> bool:
    """Whether a webhook really came from our gateway phone, recently.

    The signature covers the raw body followed by the timestamp, so neither can
    be altered; the age check stops an old capture being replayed.
    """
    key = settings.smsgate_webhook_signing_key
    if not key or not timestamp or not signature:
        return False
    try:
        age = abs((now if now is not None else time.time()) - int(timestamp))
    except ValueError:
        return False
    if age > WEBHOOK_MAX_AGE_SECONDS:
        return False
    expected = hmac.new(key.encode(), body + timestamp.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip().lower())


async def list_webhooks() -> list[dict[str, Any]]:
    response = await _request("GET", "/webhooks")
    if response.status_code != 200:
        _raise_for(response)
    data = response.json()
    return [w for w in data if isinstance(w, dict)] if isinstance(data, list) else []


async def register_received_webhook(url: str) -> dict[str, Any]:
    """Point the pinned phone's `sms:received` webhook at `url`. Re-running replaces it."""
    body: dict[str, Any] = {"id": WEBHOOK_ID, "url": url, "event": "sms:received"}
    if settings.smsgate_device_id:
        body["deviceId"] = settings.smsgate_device_id
    response = await _request("POST", "/webhooks", json=body)
    if response.status_code not in (200, 201):
        _raise_for(response)
    try:
        return response.json()
    except ValueError:
        return body


async def delete_webhook(webhook_id: str = WEBHOOK_ID) -> None:
    response = await _request("DELETE", f"/webhooks/{webhook_id}")
    if response.status_code not in (200, 204, 404):
        _raise_for(response)
