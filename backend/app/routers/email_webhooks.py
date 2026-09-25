"""
Inbound email webhooks.

One endpoint receives everything the provider sends: prospect replies and
delivery events arrive on the same signed hook. The signature is checked before
the body is looked at, and an unsigned request is accepted only when DEBUG is
on — the same rule the Twilio webhooks follow.

The endpoint always answers 200 once the payload is authentic. A provider that
gets an error retries, and retrying a reply we have already stored achieves
nothing; the handlers are idempotent so a duplicate is cheap, but there is no
reason to invite one.
"""

import logging

from fastapi import APIRouter, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.db import get_db
from app.services import inbound_email
from app.services.email import get_provider

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks/email", tags=["email-webhooks"])


@router.post("/inbound")
async def inbound(request: Request, db: AsyncSession = Depends(get_db)) -> Response:
    """Prospect replies and delivery events from the email provider."""
    body = await request.body()
    provider = get_provider()
    if not provider.verify_webhook(dict(request.headers), body):
        # Same answer for a bad signature as for a malformed body: nothing here
        # tells an unauthenticated caller what the platform expects.
        logger.warning("Rejected an email webhook with an invalid signature")
        return Response(status_code=403)

    try:
        payload = await request.json()
    except Exception:
        return Response(status_code=400)
    if not isinstance(payload, dict):
        return Response(status_code=400)

    outcome = "ignored"
    message = provider.parse_inbound(payload)
    if message:
        message = await provider.complete_inbound(message)
        outcome = await inbound_email.handle_inbound(db, message) or "ignored"
        await db.commit()
    else:
        event = provider.parse_event(payload)
        if event:
            outcome = await inbound_email.handle_event(db, event) or "ignored"
            await db.commit()

    logger.info("Email webhook %s -> %s", payload.get("type", "?"), outcome)
    return Response(status_code=200)
