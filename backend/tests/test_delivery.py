"""Durable delivery of events to a workspace's webhook and CRM.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
Every HTTP call to an outside service is replaced; nothing leaves the machine.
"""
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import httpx
import test_billing_campaign_safety as fixtures
from sqlalchemy import func, select

from app.core.security import encrypt_secret
from app.models.db_models import Delivery, utcnow
from app.routers.auth import _erase_workspace
from app.services import delivery


class DeliveryTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def with_webhook(self, url="https://hooks.example.com/khoj"):
        self.tenant.webhook_url = url
        self.tenant.webhook_secret_enc = encrypt_secret("test-secret")
        await self.db.commit()

    async def queued(self, **kw) -> Delivery:
        await self.with_webhook()
        row = Delivery(tenant_id=self.tenant.id, target="webhook", event="prospect.interested",
                       payload={"data": {"lead": {"id": "lead_1"}}}, endpoint=self.tenant.webhook_url, **kw)
        self.db.add(row)
        await self.db.commit()
        return row

    # ── The event is written down before anything is sent ──

    async def test_an_event_is_recorded_even_if_sending_never_happens(self):
        await self.with_webhook()
        delivery.queue(self.db, self.tenant, "prospect.interested", {"lead": {"id": "lead_1"}},
                       lead={"id": "lead_1"}, call={"id": "call_1"})
        await self.db.commit()
        rows = (await self.db.execute(select(Delivery))).scalars().all()
        self.assertEqual(len(rows), 1, "a webhook delivery must be recorded")
        self.assertEqual((rows[0].status, rows[0].attempts), ("pending", 0))

    async def test_nothing_is_queued_when_no_integration_is_configured(self):
        delivery.queue(self.db, self.tenant, "call.analyzed", {"call": {"id": "call_1"}})
        await self.db.commit()
        self.assertEqual((await self.db.execute(select(func.count()).select_from(Delivery))).scalar_one(), 0)

    async def test_hubspot_is_queued_only_for_an_interested_prospect(self):
        self.tenant.hubspot_token_enc = encrypt_secret("pat-test")
        await self.db.commit()
        delivery.queue(self.db, self.tenant, "call.analyzed", {"call": {}}, lead={"id": "l"}, call={"id": "c"})
        delivery.queue(self.db, self.tenant, "prospect.interested", {}, lead={"id": "l"}, call={"id": "c"})
        await self.db.commit()
        targets = (await self.db.execute(select(Delivery.target, Delivery.event))).all()
        self.assertEqual(targets, [("hubspot", "prospect.interested")])

    # ── Sending, retrying, giving up ──

    async def test_a_successful_delivery_is_marked_and_not_repeated(self):
        row = await self.queued()
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(True, "HTTP 200"))) as send:
            await delivery.tick()
            await delivery.tick()
        send.assert_awaited_once()
        await self.db.refresh(row)
        self.assertEqual(row.status, "delivered")
        self.assertIsNotNone(row.delivered_at)

    async def test_a_failure_is_retried_later_with_the_reason_kept(self):
        row = await self.queued()
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(False, "HTTP 503"))):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual((row.status, row.attempts, row.last_error), ("pending", 1, "HTTP 503"))
        self.assertGreater(row.next_attempt_at, utcnow(), "a failed delivery must wait before trying again")

    async def test_a_waiting_delivery_is_not_attempted_early(self):
        await self.queued(next_attempt_at=utcnow() + timedelta(minutes=5))
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock()) as send:
            await delivery.tick()
        send.assert_not_awaited()

    async def test_delivery_gives_up_after_the_last_attempt(self):
        row = await self.queued(attempts=delivery.MAX_ATTEMPTS - 1)
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(False, "HTTP 500"))):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual(row.status, "failed")
        self.assertEqual(row.attempts, delivery.MAX_ATTEMPTS)

    async def test_a_receiver_that_comes_back_still_gets_the_event(self):
        """The point of the queue: an endpoint down for a while loses nothing."""
        row = await self.queued()
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(False, "ConnectError"))):
            await delivery.tick()
        await self.db.refresh(row)
        row.next_attempt_at = utcnow() - timedelta(seconds=1)  # The wait passes.
        await self.db.commit()
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(True, "HTTP 200"))):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual(row.status, "delivered")

    async def test_an_interrupted_delivery_is_picked_up_again(self):
        """A worker killed mid-send leaves a lease that expires."""
        row = await self.queued(lease_until=utcnow() - timedelta(seconds=1))
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(True, "HTTP 200"))):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual(row.status, "delivered")

    async def test_a_delivery_another_worker_holds_is_left_alone(self):
        await self.queued(lease_until=utcnow() + timedelta(minutes=1))
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock()) as send:
            await delivery.tick()
        send.assert_not_awaited()

    async def test_the_current_url_is_used_so_fixing_it_rescues_the_event(self):
        row = await self.queued()
        self.tenant.webhook_url = "https://hooks.example.com/corrected"
        await self.db.commit()
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(True, "HTTP 200"))) as send:
            await delivery.tick()
        self.assertEqual(send.await_args.args[0], "https://hooks.example.com/corrected")
        await self.db.refresh(row)
        self.assertEqual(row.endpoint, "https://hooks.example.com/corrected")

    async def test_an_unexpected_error_does_not_lose_the_delivery(self):
        row = await self.queued()
        with patch("app.services.delivery.deliver_webhook", side_effect=RuntimeError("boom")):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual(row.status, "pending")
        self.assertIn("Unexpected error", row.last_error)

    async def test_hubspot_failures_are_reported_not_swallowed(self):
        from app.services.integrations import HubSpotError

        self.tenant.hubspot_token_enc = encrypt_secret("pat-test")
        await self.db.commit()
        row = Delivery(tenant_id=self.tenant.id, target="hubspot", event="prospect.interested",
                       payload={"lead": {"id": "l"}, "call": {"id": "c"}}, endpoint="HubSpot")
        self.db.add(row)
        await self.db.commit()
        with patch("app.services.delivery.hubspot_push",
                   new=AsyncMock(side_effect=HubSpotError("Could not create the HubSpot contact (401)."))):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual(row.status, "pending")
        self.assertIn("401", row.last_error)

    # ── What the workspace can see and do ──

    async def test_the_workspace_sees_its_deliveries_and_their_state(self):
        await self.queued(status="failed", attempts=delivery.MAX_ATTEMPTS, last_error="HTTP 500")
        await self.queued(status="delivered", delivered_at=utcnow())
        result = await self.client.get("/integrations/deliveries")
        self.assertEqual(result.status_code, 200)
        body = result.json()
        self.assertEqual(body["counts"], {"pending": 0, "delivered": 1, "failed": 1})
        self.assertEqual({d["status"] for d in body["deliveries"]}, {"failed", "delivered"})

    async def test_a_failed_delivery_can_be_retried(self):
        row = await self.queued(status="failed", attempts=delivery.MAX_ATTEMPTS, last_error="HTTP 500")
        result = await self.client.post(f"/integrations/deliveries/{row.id}/retry")
        self.assertEqual(result.status_code, 200)
        await self.db.refresh(row)
        self.assertEqual((row.status, row.attempts, row.last_error), ("pending", 0, ""))
        with patch("app.services.delivery.deliver_webhook", new=AsyncMock(return_value=(True, "HTTP 200"))):
            await delivery.tick()
        await self.db.refresh(row)
        self.assertEqual(row.status, "delivered")

    async def test_a_delivered_event_is_not_sent_twice_by_a_retry(self):
        row = await self.queued(status="delivered", delivered_at=utcnow())
        self.assertEqual((await self.client.post(f"/integrations/deliveries/{row.id}/retry")).status_code, 400)

    async def test_deliveries_of_another_workspace_are_not_visible(self):
        from app.models.db_models import Tenant

        other = Tenant(name="Other workspace")
        self.db.add(other)
        await self.db.flush()
        self.db.add(Delivery(tenant_id=other.id, target="webhook", event="call.analyzed", endpoint="https://x"))
        await self.db.commit()
        body = (await self.client.get("/integrations/deliveries")).json()
        self.assertEqual(body["deliveries"], [])
        self.assertEqual(body["counts"]["pending"], 0)

    async def test_a_deleted_workspace_takes_its_deliveries_with_it(self):
        await self.queued()
        await _erase_workspace(self.db, self.tenant.id)
        await self.db.commit()
        self.assertEqual((await self.db.execute(select(func.count()).select_from(Delivery))).scalar_one(), 0)

    async def test_the_signature_still_protects_the_payload(self):
        """The queue changed when events are sent, not how a receiver verifies them."""
        from app.services.integrations import sign

        sent = {}

        async def fake_post(self, url, content=None, headers=None, **kw):  # noqa: ANN001
            sent["headers"], sent["body"] = headers, content
            return httpx.Response(200)

        await self.queued()
        with patch("httpx.AsyncClient.post", new=fake_post):
            await delivery.tick()
        self.assertEqual(sent["headers"]["X-ASA-Signature"], sign("test-secret", sent["body"]))


if __name__ == "__main__":
    unittest.main()
