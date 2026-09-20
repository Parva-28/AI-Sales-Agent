"""
Twilio telephony (journey step 5): the platform's built-in calling service or
the tenant's own Twilio account (credentials stored encrypted).
"""

import asyncio
import logging
from urllib.parse import urlencode

from twilio.base.exceptions import TwilioRestException
from twilio.request_validator import RequestValidator
from twilio.rest import Client

from app.config import settings
from app.core.security import decrypt_secret
from app.models.db_models import Call, Tenant
from app.services.phones import phone_digits

logger = logging.getLogger(__name__)

# A Twilio trial account refuses most optional call parameters with
# "trial accounts have limited parameter access". Verified against a live trial
# on 18 Sep 2026: To, From, Url, StatusCallback and StatusCallbackEvent are
# accepted; Method, StatusCallbackMethod, Timeout, Record, MachineDetection,
# MachineDetectionTimeout and the recording callbacks are refused.
#
# The omitted parameters cost nothing except the two features named in
# TRIAL_LIMITATIONS: Twilio's defaults for Method and StatusCallbackMethod are
# already POST, and the default ring timeout is 60 seconds rather than 25.
TRIAL_PARAMETER_ERROR = "limited parameter access"
TRIAL_LIMITATIONS = (
    "Call recording is unavailable on a Twilio trial account.",
    "A Twilio trial account does not detect voicemail, so the agent listens for the greeting instead "
    "and leaves its message when it hears one.",
)

# Set once a trial refusal is seen, so later calls skip the doomed first attempt.
_trial_limited = False


def trial_limited() -> bool:
    return _trial_limited


class TelephonyError(Exception):
    pass


def credentials(tenant: Tenant) -> tuple[str, str, str]:
    if tenant.telephony_mode == "own":
        sid, token = decrypt_secret(tenant.twilio_account_sid_enc), decrypt_secret(tenant.twilio_auth_token_enc)
        number = tenant.twilio_from_number or ""
        if not (sid and token and number):
            raise TelephonyError("Your own Twilio account is selected but not fully configured (Settings → Calling).")
        return sid, token, number
    if not settings.twilio_configured:
        raise TelephonyError("The platform calling service is not configured on this server.")
    return settings.twilio_account_sid, settings.twilio_auth_token, settings.twilio_phone_number


def auth_token_for(tenant: Tenant | None) -> str:
    if tenant and tenant.telephony_mode == "own":
        return decrypt_secret(tenant.twilio_auth_token_enc)
    return settings.twilio_auth_token


def telephony_status(tenant: Tenant) -> dict:
    try:
        credentials(tenant)
        ready, reason = True, ""
    except TelephonyError as e:
        ready, reason = False, str(e)
    public = settings.public_base_url.startswith("https://") and "localhost" not in settings.public_base_url
    if ready and not public:
        ready, reason = False, "PUBLIC_BASE_URL must be a public HTTPS URL (deployed host or ngrok) so Twilio can reach the AI agent."
    return {"ready": ready, "reason": reason, "mode": tenant.telephony_mode,
            "limitations": list(TRIAL_LIMITATIONS) if _trial_limited else []}


def number_allowed(tenant: Tenant, number: str | None) -> bool:
    """Platform-paid calls may only reach the allow-list (when one is set)."""
    allow = settings.platform_call_allowlist_digits
    return tenant.telephony_mode == "own" or not allow or phone_digits(number) in allow


NOT_ALLOWED = "This number is not on the platform's approved call list. Use your own Twilio account to call it."


def webhook_url(path: str, **params: str) -> str:
    base = settings.public_base_url.rstrip("/")
    query = f"?{urlencode(params)}" if params else ""
    return f"{base}/api/v1/twilio{path}{query}"


async def place_call(tenant: Tenant, call: Call, voicemail_detection: bool) -> str:
    status = telephony_status(tenant)
    if not status["ready"]:
        raise TelephonyError(status["reason"])
    if not number_allowed(tenant, call.to_number):
        raise TelephonyError(NOT_ALLOWED)
    sid, token, from_number = credentials(tenant)
    client = Client(sid, token)

    def params(full: bool) -> dict:
        """The full parameter set, or the subset a trial account accepts."""
        common = {
            "to": call.to_number,
            "from_": from_number,
            "url": webhook_url("/voice/answer", call_id=call.id),
            "status_callback": webhook_url("/voice/status", call_id=call.id),
            "status_callback_event": ["initiated", "ringing", "answered", "completed"],
        }
        if not full:
            return common
        return {
            **common,
            "method": "POST",
            "status_callback_method": "POST",
            "machine_detection": "DetectMessageEnd" if voicemail_detection else "Enable",
            "machine_detection_timeout": 10,
            "timeout": 25,
            "record": True,
            "recording_status_callback": webhook_url("/voice/recording", call_id=call.id),
            "recording_status_callback_method": "POST",
        }

    global _trial_limited
    try:
        created = await asyncio.to_thread(lambda: client.calls.create(**params(full=not _trial_limited)))
    except TwilioRestException as e:
        if _trial_limited or TRIAL_PARAMETER_ERROR not in (e.msg or ""):
            raise TelephonyError(f"Twilio rejected the call: {e.msg}") from e
        # A trial account: retry without the parameters it will not accept, and
        # remember so the next call goes straight to the reduced set.
        _trial_limited = True
        logger.warning("Twilio trial account detected: calling without recording or voicemail detection")
        try:
            created = await asyncio.to_thread(lambda: client.calls.create(**params(full=False)))
        except TwilioRestException as retry_error:
            raise TelephonyError(f"Twilio rejected the call: {retry_error.msg}") from retry_error
    call.from_number = from_number
    return created.sid


async def hangup(tenant: Tenant, call_sid: str) -> None:
    sid, token, _ = credentials(tenant)
    client = Client(sid, token)
    await asyncio.to_thread(lambda: client.calls(call_sid).update(status="completed"))


async def delete_recordings(tenant: Tenant, recording_urls: list[str]) -> int:
    """Best-effort removal of call recordings from Twilio when a workspace is deleted."""
    sids = [u.rstrip("/").rsplit("/", 1)[-1].split(".")[0] for u in recording_urls if u and "/Recordings/" in u]
    if not sids:
        return 0
    try:
        sid, token, _ = credentials(tenant)
    except TelephonyError:
        return 0
    client = Client(sid, token)

    def _delete() -> int:
        removed = 0
        for rec_sid in sids:
            try:
                client.recordings(rec_sid).delete()
                removed += 1
            except Exception:  # already gone, or credentials changed since the call
                logger.warning("Could not delete Twilio recording %s", rec_sid)
        return removed

    return await asyncio.to_thread(_delete)


async def verify_credentials(account_sid: str, auth_token: str, from_number: str) -> None:
    client = Client(account_sid, auth_token)

    def _check():
        client.api.accounts(account_sid).fetch()
        numbers = client.incoming_phone_numbers.list(phone_number=from_number, limit=1)
        verified = client.outgoing_caller_ids.list(phone_number=from_number, limit=1)
        return bool(numbers or verified)

    try:
        owns_number = await asyncio.to_thread(_check)
    except TwilioRestException as e:
        raise TelephonyError(f"Twilio credentials were rejected: {e.msg}") from e
    if not owns_number:
        raise TelephonyError(f"{from_number} is not a number on this Twilio account.")


def valid_signature(tenant: Tenant | None, url: str, params: dict, signature: str) -> bool:
    token = auth_token_for(tenant)
    if not token or not signature:
        return False
    return RequestValidator(token).validate(url, params, signature)
