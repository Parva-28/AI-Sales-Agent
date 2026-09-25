"""
Replies to booking texts, delivered by the SMS gateway phone.

In SMSGate Cloud mode there is no inbox to read: the Android phone itself POSTs
an `sms:received` webhook for every text it receives, to the URL registered by
scripts/register_sms_webhook.py. This is the only way a prospect's STOP reaches
the platform, so it is checked strictly:

* the signature (HMAC-SHA256 over the raw body followed by X-Timestamp, keyed
  with the app's Settings -> Webhooks -> Signing Key) must match, and the
  timestamp must be within five minutes, before the body is even parsed;
* only the pinned gateway phone (SMSGATE_DEVICE_ID) is listened to.

An authentic request is always answered 200 once handled. The phone retries a
failed delivery for days, and handling is idempotent, so a repeat is harmless;
an error would only invite more of them.
"""

import json
import logging

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.services import booking, sms_gateway

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/sms", tags=["sms-webhooks"])

RECEIVED_EVENTS = ("sms:received", "sms:batch:received")


def _messages(data: dict) -> list[dict]:
    """The received texts in either the single or the batch shape."""
    payload = data.get("payload")
    if data.get("event") == "sms:received":
        return [payload] if isinstance(payload, dict) else []
    batch = payload.get("messages") if isinstance(payload, dict) else data.get("messages")
    return [m for m in batch or [] if isinstance(m, dict)]


@router.post("/received")
async def received(request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    body = await request.body()
    timestamp = request.headers.get("X-Timestamp", "")
    signature = request.headers.get("X-Signature", "")
    if not sms_gateway.verify_webhook(body, timestamp, signature):
        # Same answer whether the key is unset, the signature wrong or the
        # request too old: nothing here tells a caller what would pass.
        logger.warning("Rejected an SMS webhook that was not signed by the gateway phone")
        return Response(status_code=403)
    try:
        data = json.loads(body)
    except ValueError:
        return Response(status_code=400)
    if not isinstance(data, dict):
        return Response(status_code=400)

    if data.get("event") not in RECEIVED_EVENTS:
        return Response(status_code=200)  # other events are not ours to act on
    if settings.smsgate_device_id and data.get("deviceId") != settings.smsgate_device_id:
        logger.warning("Ignored an SMS webhook from a phone other than SMSGATE_DEVICE_ID")
        return Response(status_code=200)

    opted_out = 0
    for message in _messages(data):
        opted_out += await booking.apply_inbound_sms(
            db, str(message.get("sender") or ""), str(message.get("message") or ""),
            str(message.get("messageId") or ""))
    await db.commit()
    logger.info("SMS webhook %s handled; %s workspace opt-out(s)", data.get("event"), opted_out)
    return Response(status_code=200)
