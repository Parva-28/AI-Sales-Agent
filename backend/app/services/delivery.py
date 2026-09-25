"""
Durable delivery of events to a workspace's webhook and CRM.

Every event is written to the `deliveries` table before anything is sent, so a
restart, a crash or an endpoint that is briefly down cannot lose it. A worker
picks up due rows, attempts them, and backs off between attempts. What happened
to each delivery stays visible in the workspace's integrations settings.

The delivery is attempted against the workspace's *current* endpoint and
credentials, so correcting a wrong URL or an expired token makes pending
deliveries succeed without rebuilding them.
"""

import asyncio
import logging
from datetime import timedelta
from typing import Any, Optional, Sequence

import httpx
from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt_secret
from app.db import SessionLocal
from app.models.db_models import Delivery, Tenant, utcnow
from app.services import crm
from app.services.integrations import HubSpotError, call_note, deliver_webhook, hubspot_push

logger = logging.getLogger(__name__)

# Waits after the 1st, 2nd, … failed attempt. A receiver can be down overnight
# and still get the event when it comes back.
BACKOFF_SECONDS = (60, 300, 900, 3600, 21600, 86400)
MAX_ATTEMPTS = len(BACKOFF_SECONDS) + 1
LEASE_SECONDS = 120
BATCH_SIZE = 10


def queue(db: AsyncSession, tenant: Tenant, event: str, data: dict[str, Any],
          lead: Optional[dict] = None, call: Optional[dict] = None, crms: Sequence[str] = ()) -> list[Delivery]:
    """Record the deliveries this event needs. The caller's commit makes them real.

    `crms` names the connected CRMs other than HubSpot (crm.stored_connected), which
    the caller looks up: each gets its own row, so one CRM being down never holds up
    or repeats another.
    """
    rows: list[Delivery] = []
    if tenant.webhook_url and tenant.webhook_secret_enc:
        rows.append(Delivery(tenant_id=tenant.id, target="webhook", event=event,
                             payload={"data": data}, endpoint=tenant.webhook_url))
    if event == "prospect.interested" and tenant.hubspot_token_enc and lead and call:
        rows.append(Delivery(tenant_id=tenant.id, target="hubspot", event=event,
                             payload={"lead": lead, "call": call}, endpoint="HubSpot"))
    if event == "prospect.interested" and lead and call:
        for provider in crms:
            if provider in crm.STORED:
                rows.append(Delivery(tenant_id=tenant.id, target=provider, event=event,
                                     payload={"lead": lead, "call": call}, endpoint=crm.PROVIDERS[provider]))
    for row in rows:
        db.add(row)
    return rows


async def _attempt(db: AsyncSession, tenant: Tenant, delivery: Delivery) -> tuple[bool, str]:
    """Try once. Returns whether it landed and a short reason to show the workspace."""
    if delivery.target == "webhook":
        if not tenant.webhook_url or not tenant.webhook_secret_enc:
            return False, "No webhook is configured for this workspace"
        delivery.endpoint = tenant.webhook_url
        return await deliver_webhook(tenant.webhook_url, decrypt_secret(tenant.webhook_secret_enc),
                                     tenant.id, delivery.event, delivery.payload.get("data", {}))
    if delivery.target == "hubspot":
        if not tenant.hubspot_token_enc:
            return False, "HubSpot is not connected for this workspace"
        lead, call = delivery.payload.get("lead") or {}, delivery.payload.get("call") or {}
        try:
            await hubspot_push(decrypt_secret(tenant.hubspot_token_enc), lead, call_note(lead, call))
            return True, "Contact and note created"
        except HubSpotError as exc:
            return False, str(exc)[:300]
        except httpx.HTTPError as exc:
            return False, type(exc).__name__
    if delivery.target in crm.STORED:
        lead, call = delivery.payload.get("lead") or {}, delivery.payload.get("call") or {}
        try:
            record_id = await crm.push(db, tenant, delivery.target, lead, call_note(lead, call))
            return True, f"Lead {record_id} and note saved"
        except crm.CrmError as exc:
            return False, str(exc)[:300]
    return False, f"Unknown delivery target '{delivery.target}'"


async def process(delivery_id: str) -> None:
    """Attempt one delivery, then record what happened and when to try again."""
    async with SessionLocal() as db:
        delivery = await db.get(Delivery, delivery_id)
        if delivery is None or delivery.status != "pending":
            return
        tenant = await db.get(Tenant, delivery.tenant_id)
        if tenant is None:  # The workspace was deleted while this was queued.
            await db.delete(delivery)
            await db.commit()
            return
        delivery.attempts += 1
        try:
            landed, detail = await _attempt(db, tenant, delivery)
        except Exception as exc:  # A bug here must not lose the row or stop the worker.
            logger.exception("Delivery %s raised", delivery_id)
            landed, detail = False, f"Unexpected error: {type(exc).__name__}"
        now = utcnow()
        delivery.last_error = "" if landed else detail[:300]
        delivery.lease_until = None
        if landed:
            delivery.status, delivery.delivered_at = "delivered", now
        elif delivery.attempts >= MAX_ATTEMPTS:
            delivery.status = "failed"
            logger.warning("Delivery %s to %s gave up after %s attempts: %s",
                           delivery_id, delivery.target, delivery.attempts, detail)
        else:
            delivery.next_attempt_at = now + timedelta(seconds=BACKOFF_SECONDS[delivery.attempts - 1])
        await db.commit()


async def tick() -> None:
    """Claim the deliveries that are due and attempt them."""
    now = utcnow()
    async with SessionLocal() as db:
        due = (await db.execute(select(Delivery.id).where(
            Delivery.status == "pending",
            Delivery.next_attempt_at <= now,
            or_(Delivery.lease_until.is_(None), Delivery.lease_until <= now),
        ).order_by(Delivery.next_attempt_at).limit(BATCH_SIZE))).scalars().all()
        if not due:
            return
        # Claiming with the lease still free stops a second instance from taking
        # the same rows: only one UPDATE can match.
        claimed = []
        for delivery_id in due:
            taken = await db.execute(update(Delivery).where(
                Delivery.id == delivery_id, Delivery.status == "pending",
                or_(Delivery.lease_until.is_(None), Delivery.lease_until <= now),
            ).values(lease_until=now + timedelta(seconds=LEASE_SECONDS)))
            if taken.rowcount == 1:
                claimed.append(delivery_id)
        await db.commit()
    results = await asyncio.gather(*(process(delivery_id) for delivery_id in claimed), return_exceptions=True)
    for result in results:
        if isinstance(result, Exception):
            logger.error("Delivery worker failed; the lease will expire: %s", type(result).__name__)
