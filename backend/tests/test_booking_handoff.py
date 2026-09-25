"""Human handoff by booking link: consent on the call, the text, the booking, the follow-up.

A prospect who asks for a person is offered a text with a Calendly link. Only a
yes sends it; Calendly's API, never the browser, decides they booked; a STOP
reply arrives as the gateway phone's signed webhook; and one follow-up call
goes out, timed from the confirmed send, only when automatic follow-ups are
switched on — never if they booked, opted out, were stopped, the text did not
go, or Calendly or the gateway phone could not be checked.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
Nothing leaves the machine: SMSGate, Calendly, Twilio dialling and the AI model
are all replaced, and the database is a temporary SQLite file.
"""
import asyncio
import base64
import hashlib
import hmac
import json
import time
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx
import test_billing_campaign_safety as fixtures
from sqlalchemy import func, select
from twilio.request_validator import RequestValidator

from app.config import settings
from app.core.security import start_session
from app.models.db_models import (BookingInvite, BusinessProfile, Call, DoNotCall, Lead, Notification, SmsMessage,
                                  Tenant, User, utcnow)
from app.services import booking, calendly, sms_gateway, sms_outbox
from app.services.calendly import CalendlyError
from app.services.campaign_engine import handle_status
from app.services.sms_gateway import GatewayState, SmsGatewayError
from app.services.voice_agent import build_context
from app.services.voice_service import voice_service

API = "https://api.calendly.com"
EVENT_URL = "https://calendly.com/parvachhatrola/30min"
EVENT_TYPE_URI = f"{API}/event_types/ET-1234567890"
OTHER_TYPE_URI = f"{API}/event_types/ET-OTHER00000"
USER_URI = f"{API}/users/USER-1234567890"
DEVICE = "DEVICE123"
SIGNING_KEY = "signing-key-for-tests"
HANDOFF = {"reply": "Of course, let me arrange that.", "intent": "handoff", "is_objection": False,
           "callback_at": None, "meeting_at": None}
CLOSING = {"reply": "No problem. A colleague will contact you shortly. Goodbye!", "intent": "handoff",
           "is_objection": False, "callback_at": None, "meeting_at": None}


def state(raw: str, error: str = "", provider_id: str = "") -> GatewayState:
    return GatewayState(provider_id=provider_id, raw_state=raw, status=sms_gateway.normalize_state(raw), error=error)


def iso(moment) -> str:
    return moment.isoformat().replace("+00:00", "Z")


class ConsentReadingTests(unittest.TestCase):
    def test_a_clear_yes(self):
        for text in ("Yes please", "Yeah, sure.", "OK", "Okay, send it", "Go ahead", "Haan bhej do", "जी हाँ",
                     "Ya, no problem", "Yes, why not", "Sure, why not?"):
            with self.subTest(text=text):
                self.assertEqual(booking.consent_decision(text), "yes")

    def test_anything_else_sends_nothing(self):
        # A yes that comes with a question is still deciding ("Yes, is it free?"): the
        # question is answered and the offer asked again, rather than texting at once.
        for text, expected in (("No thanks", "no"), ("Don't text me", "no"), ("Not now", "no"),
                               ("Yes, but email it to me instead", "no"), ("Send it to my other number", "no"),
                               ("नहीं", "no"), ("What is this about?", "unclear"), ("Send what?", "unclear"),
                               ("Is that ok?", "unclear"), ("Hmm", "unclear"), ("", "unclear"),
                               ("Yes, is it free?", "unclear"), ("Okay, first tell me about the product", "unclear"),
                               ("Okay, let me think", "unclear"), ("Haan, pehle price batao", "unclear"),
                               ("Okay, English mein bolo", "unclear"), ("Sure, later", "unclear"),
                               ("Okay what is the price", "unclear")):
            with self.subTest(text=text):
                self.assertEqual(booking.consent_decision(text), expected)

    def test_frontend_url_is_read_the_way_dashboards_store_it(self):
        for raw in ('"https://app.example.test"', " https://app.example.test/ ",
                    "http://localhost:5173,https://app.example.test", "https://app.example.test,http://localhost:5173"):
            with self.subTest(raw=raw), patch.object(settings, "frontend_url", raw):
                self.assertEqual(booking.frontend_base(), "https://app.example.test")
        with patch.object(settings, "frontend_url", "http://localhost:5173"), patch.object(settings, "debug", False):
            self.assertFalse(booking._public_frontend(), "a link to localhost cannot open on a phone")

    def test_stop_replies_and_numbers(self):
        for text in ("STOP", "stop please", "Unsubscribe", "opt out"):
            self.assertTrue(booking.is_stop(text))
        self.assertFalse(booking.is_stop("Please don't stop, I will book tomorrow"))
        self.assertTrue(booking.same_number("+919800000001", "9800000001"), "sender without country code")
        self.assertTrue(booking.same_number("+919800000001", "+91 98000 00001"))
        self.assertFalse(booking.same_number("+919800000001", "+919800000002"))
        self.assertFalse(booking.same_number("+919800000001", "0001"), "never on a handful of digits")


class UriValidationTests(unittest.TestCase):
    def test_only_calendly_api_resources_are_accepted(self):
        good_event = f"{API}/scheduled_events/EVT-11112222"
        self.assertEqual(calendly.event_uuid(good_event), "EVT-11112222")
        self.assertEqual(calendly.invitee_uuids(f"{good_event}/invitees/INV-33334444"), ("EVT-11112222", "INV-33334444"))
        for bad in ("http://api.calendly.com/scheduled_events/EVT-11112222",
                    "https://api.calendly.com.evil.example/scheduled_events/EVT-11112222",
                    "https://evil.example/scheduled_events/EVT-11112222",
                    f"{good_event}/../../users/me", f"{good_event}?x=1", ""):
            with self.subTest(uri=bad), self.assertRaises(ValueError):
                calendly.event_uuid(bad)

    def test_event_links_are_normalised(self):
        self.assertEqual(calendly.normalize_scheduling_url("https://Calendly.com/parvachhatrola/30min/?month=2026-09"),
                         EVENT_URL)
        with self.assertRaises(ValueError):
            calendly.normalize_scheduling_url("https://example.com/parva/30min")


class ProviderContractTests(unittest.IsolatedAsyncioTestCase):
    """The exact requests sent to SMSGate and Calendly, answered by a local mock transport."""

    def setUp(self):
        patcher = patch.multiple(settings, smsgate_enabled=True, smsgate_username="gateway-user",
                                 smsgate_password="gateway-secret", smsgate_device_id=DEVICE,
                                 smsgate_base_url="https://api.sms-gate.app/3rdparty/v1",
                                 smsgate_webhook_signing_key=SIGNING_KEY,
                                 calendly_token="calendly-test-token", calendly_api_base=API)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.seen: list[httpx.Request] = []
        real_client = httpx.AsyncClient

        def client(handler):
            def make(*args, **kwargs):
                kwargs["transport"] = httpx.MockTransport(lambda request: (self.seen.append(request), handler(request))[1])
                return real_client(*args, **kwargs)
            return make

        self.client_for = client

    async def test_smsgate_send_and_duplicate(self):
        def handler(request: httpx.Request) -> httpx.Response:
            if request.method == "POST":
                return httpx.Response(409, json={"message": "Message with such ID already exists"})
            return httpx.Response(200, json={"id": "sms_1", "deviceId": DEVICE, "state": "Sent",
                                             "recipients": [{"phoneNumber": "+919800000001", "state": "Sent"}]})

        with patch.object(sms_gateway.httpx, "AsyncClient", new=self.client_for(handler)):
            result = await sms_gateway.send("sms_1", "+919800000001", "Hi Rahul")
        post, get = self.seen
        self.assertEqual((post.method, str(post.url)), ("POST", "https://api.sms-gate.app/3rdparty/v1/messages"))
        body = json.loads(post.content)
        self.assertEqual(body["id"], "sms_1")
        self.assertEqual(body["textMessage"], {"text": "Hi Rahul"})
        self.assertEqual(body["phoneNumbers"], ["+919800000001"])
        self.assertEqual(body["deviceId"], DEVICE, "sent only through the pinned phone")
        self.assertTrue(body["withDeliveryReport"])
        self.assertEqual(post.headers["authorization"],
                         "Basic " + base64.b64encode(b"gateway-user:gateway-secret").decode())
        self.assertEqual(str(get.url), "https://api.sms-gate.app/3rdparty/v1/messages/sms_1",
                         "a duplicate id is looked up, not sent again")
        self.assertEqual((result.status, result.provider_id), ("sent", "sms_1"))

    async def test_smsgate_errors_never_carry_the_password(self):
        for status, retryable in ((401, False), (400, False), (503, True), (500, True)):
            with self.subTest(status=status), \
                 patch.object(sms_gateway.httpx, "AsyncClient",
                              new=self.client_for(lambda r, s=status: httpx.Response(s, json={"message": "nope"}))):
                with self.assertRaises(SmsGatewayError) as raised:
                    await sms_gateway.send("sms_2", "+919800000001", "Hi")
                self.assertEqual(raised.exception.retryable, retryable)
                self.assertNotIn("gateway-secret", str(raised.exception))

    async def test_the_reply_webhook_is_registered_for_the_pinned_phone(self):
        with patch.object(sms_gateway.httpx, "AsyncClient", new=self.client_for(lambda r: httpx.Response(201, json={}))):
            await sms_gateway.register_received_webhook("https://api.example.test/api/v1/webhooks/sms/received")
        request = self.seen[0]
        self.assertEqual((request.method, str(request.url)), ("POST", "https://api.sms-gate.app/3rdparty/v1/webhooks"))
        self.assertEqual(json.loads(request.content), {
            "id": sms_gateway.WEBHOOK_ID, "url": "https://api.example.test/api/v1/webhooks/sms/received",
            "event": "sms:received", "deviceId": DEVICE})

    def test_webhook_signatures_follow_the_documented_scheme(self):
        body, stamp = b'{"event":"sms:received"}', str(int(time.time()))
        # SMSGate docs: HMAC-SHA256 over payload + timestamp, hex digest.
        good = hmac.new(SIGNING_KEY.encode(), body + stamp.encode(), hashlib.sha256).hexdigest()
        self.assertTrue(sms_gateway.verify_webhook(body, stamp, good))
        self.assertFalse(sms_gateway.verify_webhook(body + b" ", stamp, good), "the body is covered")
        self.assertFalse(sms_gateway.verify_webhook(body, str(int(stamp) + 1), good), "the timestamp is covered")
        old = str(int(time.time()) - 600)
        stale = hmac.new(SIGNING_KEY.encode(), body + old.encode(), hashlib.sha256).hexdigest()
        self.assertFalse(sms_gateway.verify_webhook(body, old, stale), "a replay older than five minutes")
        with patch.object(settings, "smsgate_webhook_signing_key", ""):
            self.assertFalse(sms_gateway.verify_webhook(body, stamp, good), "no key, no trust")

    async def test_calendly_token_only_goes_to_the_api_host(self):
        with patch.object(calendly.httpx, "AsyncClient",
                          new=self.client_for(lambda r: httpx.Response(200, json={"resource": {"uri": USER_URI}}))):
            await calendly._get(f"{API}/users/me")
            with self.assertRaises(CalendlyError):
                await calendly._get("https://evil.example/users/me")
        self.assertEqual(len(self.seen), 1)
        self.assertEqual(self.seen[0].headers["authorization"], "Bearer calendly-test-token")
        with patch.object(calendly.httpx, "AsyncClient",
                          new=self.client_for(lambda r: httpx.Response(500))), self.assertRaises(CalendlyError):
            await calendly._get(f"{API}/users/me")


class BookingHandoffTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp_base = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def asyncSetUp(self):
        await self.asyncSetUp_base()
        patcher = patch.multiple(settings, smsgate_enabled=True, smsgate_username="gateway-user",
                                 smsgate_password="gateway-secret", smsgate_device_id=DEVICE,
                                 smsgate_webhook_signing_key=SIGNING_KEY, calendly_token="calendly-test-token",
                                 calendly_event_type_url=EVENT_URL, calendly_api_base=API,
                                 frontend_url="https://app.example.test", booking_followup_enabled=True,
                                 booking_followup_minutes=5, booking_max_followup_calls=1)
        patcher.start()
        self.addCleanup(patcher.stop)
        calendly.clear_cache()
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, company_name="Futurrizon", validation_status="approved"))
        self.tenant.handoff_number = "+919811111111"  # a transfer is available, and must not win over consent
        await self.db.commit()

    # ── fixtures ────────────────────────────────────────────────────────────

    async def new_lead(self, phone="+919800000001", **kw) -> Lead:
        lead = Lead(tenant_id=self.tenant.id, origin="manual", dedupe_key=uuid4().hex, prospect_name="Rahul Sharma",
                    company_name="Acme", phone=phone, email="rahul@acme.example", timezone="Asia/Kolkata",
                    requirement_text="Needs a SharePoint intranet", source_platform="Manual", **kw)
        self.db.add(lead)
        await self.db.flush()
        return lead

    async def live_call(self, lead: Lead | None = None) -> Call:
        lead = lead or await self.new_lead()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, campaign_id=self.campaign.id, channel="phone",
                    direction="outbound", status="in_progress", to_number=lead.phone, language="en-IN",
                    transcript=[{"speaker": "agent", "text": "Hello, this is Rizzon from Futurrizon."}], turn_count=1)
        self.db.add(call)
        await self.db.commit()
        return call

    async def speak(self, call: Call, speech: str):
        query = f"call_id={call.id}"
        form = {"CallSid": "CAtest", "CallStatus": "in-progress", "SpeechResult": speech, "Confidence": "0.9"}
        url = f"{settings.public_base_url.rstrip('/')}/api/v1/twilio/voice/turn?{query}"
        signature = RequestValidator(settings.twilio_auth_token).compute_signature(url, form)
        with patch.object(voice_service, "is_configured", return_value=(False, ["SARVAM_API_KEY"])):
            return await self.client.post(f"/twilio/voice/turn?{query}", data=form,
                                          headers={"X-Twilio-Signature": signature})

    async def reply_webhook(self, payload: dict, *, key: str = SIGNING_KEY, stamp: int | None = None,
                            signature: str | None = None):
        """What the gateway phone POSTs for a text it received, signed as SMSGate documents."""
        body = json.dumps(payload).encode()
        stamp_s = str(stamp if stamp is not None else int(time.time()))
        sig = signature if signature is not None else hmac.new(key.encode(), body + stamp_s.encode(),
                                                               hashlib.sha256).hexdigest()
        return await self.client.post("/webhooks/sms/received", content=body,
                                      headers={"Content-Type": "application/json", "X-Timestamp": stamp_s,
                                               "X-Signature": sig})

    @staticmethod
    def received(sender: str, text: str, message_id: str = "m1", device: str = DEVICE) -> dict:
        return {"deviceId": device, "event": "sms:received", "id": "Ey6ECgOkVVFjz3CL48B8C", "webhookId": "w1",
                "payload": {"messageId": message_id, "message": text, "sender": sender,
                            "recipient": "+911111111111", "simNumber": 1, "receivedAt": "2026-09-25T15:46:11.000+05:30"}}

    async def count(self, model, *where) -> int:
        return (await self.db.execute(select(func.count()).select_from(model).where(*where))).scalar_one()

    async def text_for(self, invite: BookingInvite) -> SmsMessage:
        return (await self.db.execute(select(SmsMessage).where(
            SmsMessage.booking_invite_id == invite.id, SmsMessage.direction == "outbound"))).scalars().first()

    async def gateway_reports(self, raw: str, when=None):
        """Run the SMS worker once with the gateway reporting `raw` for every text."""
        now = when or utcnow()
        for sms in (await self.db.execute(select(SmsMessage).where(SmsMessage.direction == "outbound"))).scalars():
            sms.next_check_at = now - timedelta(seconds=1)
        await self.db.commit()
        with patch.object(sms_gateway, "send", new=AsyncMock(side_effect=lambda mid, *_: state(raw, provider_id=mid))), \
             patch.object(sms_gateway, "get_state", new=AsyncMock(side_effect=lambda mid: state(raw, provider_id=mid))), \
             patch.object(sms_outbox, "utcnow", return_value=now):
            await sms_outbox.tick()

    async def consented_invite(self, lead: Lead | None = None, *, sent: bool = True) -> BookingInvite:
        """An invite created the way the call creates it: after a yes. `sent` confirms the text left."""
        call = await self.live_call(lead)
        invite, _ = await booking.request_link(self.db, call)
        call.status = "completed"  # the prospect hung up after agreeing
        await self.db.commit()
        if sent:
            await self.gateway_reports("Sent")
            await self.db.refresh(invite)
        return invite

    async def due(self, invite: BookingInvite) -> BookingInvite:
        invite.next_followup_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        return invite

    def dialler(self, delay: float = 0.0):
        """Stands in for Twilio: records the call a real dial would create."""
        placed: list[str] = []

        async def fake(db, tenant, lead, campaign, cl, language):
            if delay:
                await asyncio.sleep(delay)
            call = Call(tenant_id=tenant.id, lead_id=lead.id, campaign_id=campaign.id if campaign else None,
                        channel="phone", direction="outbound", status="queued", to_number=lead.phone,
                        language=language)
            db.add(call)
            await db.flush()
            placed.append(call.id)
            return call

        return placed, fake

    def follow_up_env(self, placed_fake, booking_result=None, calendly_error=None, last_seen_minutes=1,
                      real_calendly=False):
        patches = [patch.object(booking, "create_and_dial", new=placed_fake),
                   patch.object(booking, "within_window", return_value=True),
                   patch.object(booking, "telephony_status", return_value={"ready": True, "reason": ""}),
                   patch.object(sms_gateway, "devices", new=AsyncMock(return_value=[
                       {"id": DEVICE, "name": "Demo phone",
                        "lastSeen": iso(utcnow() - timedelta(minutes=last_seen_minutes))}]))]
        if not real_calendly:
            find = AsyncMock(side_effect=calendly_error) if calendly_error else AsyncMock(return_value=booking_result)
            patches.append(patch.object(calendly, "find_booking", new=find))
        return patches

    async def run_followups(self, placed_fake, **kw) -> int:
        patches = self.follow_up_env(placed_fake, **kw)
        for p in patches:
            p.start()
        try:
            return await booking.followup_tick()
        finally:
            for p in reversed(patches):
                p.stop()

    def fake_calendly(self, invite: BookingInvite, *, utm_content=None, event_type=EVENT_TYPE_URI):
        event = f"{API}/scheduled_events/EVT-11112222"
        invitee = f"{event}/invitees/INV-33334444"
        start = (utcnow() + timedelta(days=2)).replace(microsecond=0)
        responses = {
            f"{API}/users/me": {"resource": {"uri": USER_URI}},
            f"{API}/event_types": {"collection": [{"uri": EVENT_TYPE_URI, "scheduling_url": EVENT_URL}],
                                   "pagination": {}},
            invitee: {"resource": {"uri": invitee, "event": event, "status": "active", "email": "someone@else.example",
                                   "created_at": iso(utcnow()),
                                   "tracking": {"utm_content": invite.token if utm_content is None else utm_content}}},
            event: {"resource": {"uri": event, "event_type": event_type, "status": "active", "start_time": iso(start)}},
        }
        requested: list[str] = []

        async def get(url, params=None):
            requested.append(url)
            if url not in responses:
                raise CalendlyError("unexpected request", "not_found")
            return responses[url]

        return event, invitee, start, requested, patch.object(calendly, "_get", new=get)

    def calendly_account(self, invite: BookingInvite, events: list[dict], *, pages: int = 2):
        """A fake Calendly account: `events` spread over `pages` pages of /scheduled_events.

        Each event dict: {uuid, type, created (datetime), start (datetime), invitees: [ {token?, email?, status?} ]}.
        """
        per_page = max(1, -(-len(events) // pages))
        chunks = [events[i:i + per_page] for i in range(0, len(events), per_page)] or [[]]
        responses: dict[str, dict] = {
            f"{API}/users/me": {"resource": {"uri": USER_URI}},
            f"{API}/event_types": {"collection": [{"uri": EVENT_TYPE_URI, "scheduling_url": EVENT_URL},
                                                  {"uri": OTHER_TYPE_URI,
                                                   "scheduling_url": "https://calendly.com/parvachhatrola/15min"}],
                                   "pagination": {}},
        }
        for n, chunk in enumerate(chunks):
            url = f"{API}/scheduled_events" if n == 0 else f"{API}/scheduled_events?page_token=PAGE{n + 1}"
            next_page = f"{API}/scheduled_events?page_token=PAGE{n + 2}" if n + 1 < len(chunks) else None
            collection = []
            for e in chunk:
                uri = f"{API}/scheduled_events/{e['uuid']}"
                collection.append({"uri": uri, "event_type": e["type"], "status": "active",
                                   "created_at": iso(e["created"]), "start_time": iso(e["start"])})
                responses[f"{uri}/invitees"] = {"collection": [
                    {"uri": f"{uri}/invitees/INV-{e['uuid']}-{k}", "event": uri,
                     "status": inv.get("status", "active"), "email": inv.get("email", "stranger@other.example"),
                     "created_at": iso(e["created"]), "text_reminder_number": inv.get("phone"),
                     "tracking": {"utm_content": inv.get("token")}}
                    for k, inv in enumerate(e["invitees"])], "pagination": {}}
            responses[url] = {"collection": collection, "pagination": {"next_page": next_page}}
        requested: list[tuple[str, dict | None]] = []

        async def get(url, params=None):
            requested.append((url, params))
            if url not in responses:
                raise CalendlyError("unexpected request", "not_found")
            return responses[url]

        return requested, patch.object(calendly, "_get", new=get)

    # ── 1-3: consent on the call ────────────────────────────────────────────

    async def test_1_a_yes_after_the_offer_sends_exactly_one_text(self):
        call = await self.live_call()
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=HANDOFF)):
            asked = await self.speak(call, "Can I speak to a real person?")
        self.assertEqual(asked.status_code, 200)
        self.assertIn(booking.OFFER_TEXT, asked.text)
        self.assertNotIn("<Hangup", asked.text, "the call stays open for the answer")
        self.assertNotIn("<Dial", asked.text, "no transfer before the prospect answers")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))

        agreed = await self.speak(call, "Yes please")
        self.assertIn("<Hangup", agreed.text)
        self.assertNotIn("<Dial", agreed.text, "someone who agreed to a text is not also transferred")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))

        invite = (await self.db.execute(select(BookingInvite))).scalars().one()
        sms = (await self.db.execute(select(SmsMessage))).scalars().one()
        await self.db.refresh(call)
        self.assertEqual((invite.tenant_id, invite.lead_id, invite.campaign_id, invite.source_call_id, invite.phone),
                         (self.tenant.id, call.lead_id, self.campaign.id, call.id, "+919800000001"))
        self.assertIsNotNone(invite.consent_recorded_at)
        self.assertGreaterEqual(len(invite.token), 32)
        self.assertGreater(invite.expires_at, utcnow() + timedelta(days=13))
        self.assertEqual(sms.body, f"Hi Rahul, book a time with our team here: "
                                   f"https://app.example.test/b/{invite.token} Reply STOP to opt out.")
        self.assertLessEqual(len(sms.body), 160, "one plain SMS segment")
        kinds = [t.get("kind") for t in call.transcript]
        self.assertIn("booking_offer", kinds)
        self.assertIn("booking_consent", kinds, "consent is recorded as a system event")
        self.assertEqual(call.agent_outcome, "handoff")
        self.assertIsNone(invite.next_followup_at, "no follow-up clock before the text has left")

        # Submitted under our own id; the gateway has only queued it so far.
        send = AsyncMock(return_value=state("Pending", provider_id=sms.id))
        with patch.object(sms_gateway, "send", new=send):
            await sms_outbox.tick()
        send.assert_awaited_once_with(sms.id, "+919800000001", sms.body)
        await self.db.refresh(invite)
        self.assertIsNone(invite.next_followup_at, "queued is not sent")

        await self.gateway_reports("Sent")
        await self.db.refresh(sms)
        await self.db.refresh(invite)
        self.assertEqual(sms.status, "sent")
        self.assertEqual(invite.sent_at, sms.sent_at)
        self.assertEqual(invite.next_followup_at, sms.sent_at + timedelta(minutes=5), "timed from the confirmed send")
        self.assertEqual(invite.status, "waiting", "delivery never decides the booking")

    async def test_2_no_consent_sends_nothing(self):
        call = await self.live_call()
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=HANDOFF)):
            await self.speak(call, "I want to talk to a human")
        with patch("app.services.voice_agent.agent_turn", new=AsyncMock(return_value=CLOSING)):
            declined = await self.speak(call, "No, don't text me")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))
        self.assertIn("<Dial", declined.text, "declining falls back to the existing transfer")
        await self.db.refresh(call)
        self.assertIn("booking_declined", [t.get("kind") for t in call.transcript])

        # A handoff never texts on its own, and an unclear answer is asked once
        # more, then treated as a no.
        call2 = await self.live_call(await self.new_lead(phone="+919800000002"))
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=HANDOFF)):
            await self.speak(call2, "Put me through to someone")
        reask = {**HANDOFF, "intent": "end", "reply": "Just to check, shall I text the link to this number?"}
        with patch("app.services.voice_agent.agent_turn", new=AsyncMock(return_value=reask)):
            again = await self.speak(call2, "What is this about?")
        self.assertNotIn("<Hangup", again.text, "an unclear answer keeps the call open")
        with patch("app.services.voice_agent.agent_turn", new=AsyncMock(return_value=CLOSING)):
            await self.speak(call2, "Hmm, maybe")
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (0, 0))

    async def test_2b_a_browser_practice_call_never_offers_a_text(self):
        call = await self.live_call()
        call.channel = "web"
        await self.db.commit()
        self.assertFalse(await booking.can_offer(self.db, call))

    async def test_2c_no_pinned_phone_means_no_offer(self):
        call = await self.live_call()
        with patch.object(settings, "smsgate_device_id", ""):
            self.assertFalse(await booking.can_offer(self.db, call))

    async def test_3_repeated_webhooks_and_retries_send_nothing_twice(self):
        call = await self.live_call()
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=HANDOFF)):
            await self.speak(call, "Can I talk to a person?")
            await self.speak(call, "Yes")
            await self.speak(call, "Yes")  # Twilio retrying the same turn
        invite, sms = await booking.request_link(self.db, call)  # the same decision again
        await self.db.commit()
        self.assertEqual((await self.count(BookingInvite), await self.count(SmsMessage)), (1, 1))

        # A submission whose response was lost is retried under the same id.
        send = AsyncMock(side_effect=[SmsGatewayError("The Android gateway phone is offline.", retryable=True),
                                      state("Pending", provider_id=sms.id)])
        with patch.object(sms_gateway, "send", new=send):
            await sms_outbox.tick()
            sms_row = await self.db.get(SmsMessage, sms.id)
            await self.db.refresh(sms_row)
            sms_row.next_check_at = utcnow() - timedelta(seconds=1)
            await self.db.commit()
            await sms_outbox.tick()
        self.assertEqual({c.args[0] for c in send.await_args_list}, {sms.id})
        self.assertEqual(await self.count(SmsMessage), 1)

    # ── 4-5: the booking page ───────────────────────────────────────────────

    async def test_4_an_open_is_counted_only_by_the_browser(self):
        invite = await self.consented_invite()
        public = await self.client.get(f"/public/booking/{invite.token}")
        self.assertEqual(public.status_code, 200)
        body = public.json()
        self.assertEqual(set(body), {"status", "companyName", "firstName", "calendlyUrl", "meetingStartAt", "expiresAt"})
        self.assertEqual((body["status"], body["companyName"], body["firstName"]), ("open", "Futurrizon", "Rahul"))
        self.assertIn(f"utm_content={invite.token}", body["calendlyUrl"])
        self.assertNotIn("9800000001", public.text, "the phone number is never exposed")
        await self.db.refresh(invite)
        self.assertIsNone(invite.first_opened_at, "a preview bot reading the page is not an open")

        self.assertEqual((await self.client.post(f"/public/booking/{invite.token}/opened")).status_code, 204)
        await self.db.refresh(invite)
        self.assertIsNotNone(invite.first_opened_at)

        self.assertEqual((await self.client.get("/public/booking/short")).status_code, 404)
        self.assertEqual((await self.client.get(f"/public/booking/{'x' * 32}")).status_code, 404)
        invite.expires_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        expired = (await self.client.get(f"/public/booking/{invite.token}")).json()
        self.assertEqual((expired["status"], expired["calendlyUrl"]), ("expired", None))

    async def test_5_only_a_booking_calendly_confirms_counts(self):
        invite = await self.consented_invite()
        event, invitee, start, requested, fake = self.fake_calendly(invite, utm_content="another-invites-token")
        with fake:
            wrong = await self.client.post(f"/public/booking/{invite.token}/scheduled",
                                           json={"eventUri": event, "inviteeUri": invitee})
        self.assertEqual(wrong.status_code, 409, "a booking carrying another token is not this one")

        with patch.object(calendly, "_get", new=AsyncMock(side_effect=CalendlyError("Calendly answered 500."))):
            down = await self.client.post(f"/public/booking/{invite.token}/scheduled",
                                          json={"eventUri": event, "inviteeUri": invitee})
        self.assertEqual(down.status_code, 503)

        calendly.clear_cache()
        event, invitee, start, requested, fake = self.fake_calendly(invite)
        with fake:
            forged = await self.client.post(f"/public/booking/{invite.token}/scheduled",
                                            json={"eventUri": "https://evil.example/scheduled_events/EVT-11112222",
                                                  "inviteeUri": invitee})
            self.assertEqual(forged.status_code, 400)
            self.assertFalse(any("evil" in url for url in requested), "the token never goes to another host")
            await self.db.refresh(invite)
            self.assertEqual(invite.status, "waiting")

            confirmed = await self.client.post(f"/public/booking/{invite.token}/scheduled",
                                               json={"eventUri": event, "inviteeUri": invitee})
        self.assertEqual(confirmed.status_code, 200)
        await self.db.refresh(invite)
        self.assertEqual((invite.status, invite.match_method, invite.calendly_event_uri), ("booked", "token", event))
        self.assertEqual(invite.meeting_start_at, start)
        self.assertIsNone(invite.next_followup_at)
        note = (await self.db.execute(select(Notification).where(Notification.type == "booking.booked"))).scalars().first()
        self.assertIsNotNone(note)
        self.assertEqual((await self.client.get(f"/public/booking/{invite.token}")).json()["status"], "booked")

    # ── reconciliation: the browser never reported the booking ─────────────

    async def test_5b_polling_finds_the_booking_on_a_later_page_and_ignores_unrelated_ones(self):
        invite = await self.consented_invite()
        before, after, later = invite.created_at - timedelta(days=1), utcnow() + timedelta(seconds=5), \
            utcnow() + timedelta(days=3)
        events = [
            # Right token, wrong event type.
            {"uuid": "EVT-OTHERTYPE1", "type": OTHER_TYPE_URI, "created": after, "start": later,
             "invitees": [{"token": invite.token}]},
            # Right type and the lead's own email, but booked before the link was sent.
            {"uuid": "EVT-TOOEARLY01", "type": EVENT_TYPE_URI, "created": before, "start": later,
             "invitees": [{"email": "rahul@acme.example"}]},
            # Right type, after the invite, another invite's token.
            {"uuid": "EVT-OTHERTOKEN", "type": EVENT_TYPE_URI, "created": after, "start": later,
             "invitees": [{"token": "someone-elses-token-000000000000000"}]},
            # Right type and token, but the invitee cancelled.
            {"uuid": "EVT-CANCELLED1", "type": EVENT_TYPE_URI, "created": after, "start": later,
             "invitees": [{"token": invite.token, "status": "canceled"}]},
            # The real one, on the second page.
            {"uuid": "EVT-THEBOOKING", "type": EVENT_TYPE_URI, "created": after, "start": later,
             "invitees": [{"token": invite.token}]},
        ]
        requested, fake = self.calendly_account(invite, events, pages=2)
        with fake:
            found = await calendly.find_booking(invite, EVENT_URL, "rahul@acme.example")
        self.assertEqual((found.event_uri, found.match_method), (f"{API}/scheduled_events/EVT-THEBOOKING", "token"))
        pages = [(u, p) for u, p in requested if "/scheduled_events" in u and "/invitees" not in u]
        self.assertEqual(len(pages), 2, "the second page was fetched")
        first_params = pages[0][1]
        self.assertEqual((first_params["user"], first_params["status"]), (USER_URI, "active"))
        self.assertNotIn(f"{API}/scheduled_events/EVT-OTHERTYPE1/invitees", [u for u, _ in requested],
                         "a booking of another event type is not even opened")

        # Without the real booking, nothing unrelated is mistaken for it.
        calendly.clear_cache()
        requested, fake = self.calendly_account(invite, events[:4], pages=2)
        with fake:
            self.assertIsNone(await calendly.find_booking(invite, EVENT_URL, "rahul@acme.example"))

    async def test_5c_email_matching_is_a_cautious_fallback(self):
        invite = await self.consented_invite()
        after, later = utcnow() + timedelta(seconds=5), utcnow() + timedelta(days=3)
        one = [{"uuid": "EVT-BYEMAIL001", "type": EVENT_TYPE_URI, "created": after, "start": later,
                "invitees": [{"email": "Rahul@Acme.example"}]}]
        requested, fake = self.calendly_account(invite, one, pages=1)
        with fake:
            found = await calendly.find_booking(invite, EVENT_URL, "rahul@acme.example")
        self.assertEqual(found.match_method, "email")
        calendly.clear_cache()
        two = one + [{"uuid": "EVT-BYEMAIL002", "type": EVENT_TYPE_URI, "created": after, "start": later,
                      "invitees": [{"email": "rahul@acme.example"}]}]
        requested, fake = self.calendly_account(invite, two, pages=1)
        with fake:
            self.assertIsNone(await calendly.find_booking(invite, EVENT_URL, "rahul@acme.example"),
                              "two bookings that both look like them prove neither")

    async def test_5d_too_many_bookings_to_check_is_an_error_not_a_no(self):
        invite = await self.consented_invite()
        after, later = utcnow() + timedelta(seconds=5), utcnow() + timedelta(days=3)
        many = [{"uuid": f"EVT-MANY{n:07d}", "type": EVENT_TYPE_URI, "created": after, "start": later,
                 "invitees": [{"token": "not-this-invite-0000000000000000000"}]}
                for n in range(calendly.MAX_EVENT_PAGES + 1)]
        requested, fake = self.calendly_account(invite, many, pages=calendly.MAX_EVENT_PAGES + 1)
        with fake, self.assertRaises(CalendlyError):
            await calendly.find_booking(invite, EVENT_URL, "rahul@acme.example")

    async def test_5e_a_booking_the_browser_never_reported_stops_the_follow_up_call(self):
        """The prospect booked and closed the tab before the page could report it."""
        invite = await self.due(await self.consented_invite())
        after, later = utcnow() + timedelta(seconds=5), utcnow() + timedelta(days=3)
        requested, fake = self.calendly_account(invite, [
            {"uuid": "EVT-UNRELATED1", "type": EVENT_TYPE_URI, "created": after, "start": later,
             "invitees": [{"token": "another-invites-token-00000000000"}]},
            {"uuid": "EVT-CLOSEDTAB1", "type": EVENT_TYPE_URI, "created": after, "start": later,
             "invitees": [{"token": invite.token}]}], pages=2)
        placed, dial = self.dialler()
        with fake:
            self.assertEqual(await self.run_followups(dial, real_calendly=True), 0)
        self.assertEqual(placed, [])
        await self.db.refresh(invite)
        self.assertEqual((invite.status, invite.match_method), ("booked", "token"))
        self.assertEqual(invite.calendly_event_uri, f"{API}/scheduled_events/EVT-CLOSEDTAB1")

    # ── 6-11: the follow-up call ────────────────────────────────────────────

    async def test_6_a_booked_lead_is_never_called_again(self):
        booked = await self.due(await self.consented_invite())
        booked.status = "booked"
        found_later = await self.due(await self.consented_invite(await self.new_lead(phone="+919800000003")))
        await self.db.commit()
        placed, fake = self.dialler()
        match = calendly.Booking(event_uri=f"{API}/scheduled_events/EVT-9", invitee_uri=f"{API}/scheduled_events/EVT-9/invitees/INV-9",
                                 start_at=utcnow() + timedelta(days=1), match_method="token")
        self.assertEqual(await self.run_followups(fake, booking_result=match), 0)
        self.assertEqual(placed, [])
        await self.db.refresh(found_later)
        self.assertEqual(found_later.status, "booked", "the re-check before dialling found the booking")

    async def test_7_an_unbooked_lead_gets_exactly_one_follow_up_five_minutes_after_the_send(self):
        invite = await self.consented_invite()
        sms = await self.text_for(invite)
        self.assertEqual(invite.next_followup_at, sms.sent_at + timedelta(minutes=5))
        placed, fake = self.dialler()
        self.assertEqual(await self.run_followups(fake), 0, "not before five minutes")

        await self.due(invite)
        self.assertEqual(await self.run_followups(fake), 1)
        await self.due(invite)  # even if something marks it due again
        self.assertEqual(await self.run_followups(fake), 0)
        self.assertEqual(len(placed), 1)

        await self.db.refresh(invite)
        follow_up = await self.db.get(Call, placed[0])
        await self.db.refresh(follow_up)
        self.assertEqual((invite.followup_count, invite.last_followup_call_id, follow_up.booking_invite_id),
                         (1, follow_up.id, invite.id))
        self.assertIsNone(invite.next_followup_at)
        ctx = await build_context(self.db, follow_up)
        self.assertIn("follow-up call", ctx.prior_context, "the agent knows why it is calling")
        self.assertIn("The text was sent", ctx.prior_context)

        # Unanswered, the follow-up is not retried like an ordinary "Call now".
        follow_up.status = "ringing"
        await handle_status(self.db, follow_up, "no-answer", 0, None)
        await self.db.commit()
        self.assertIsNone(follow_up.next_retry_at)
        invites = (await self.client.get(f"/bookings/leads/{invite.lead_id}")).json()["items"]
        self.assertEqual(invites[0]["stage"], "followup_completed")

    async def test_7b_the_clock_starts_when_the_text_leaves_not_when_it_was_queued(self):
        invite = await self.consented_invite(sent=False)
        await self.gateway_reports("Pending")
        await self.db.refresh(invite)
        self.assertIsNone(invite.next_followup_at, "a text still on an offline phone starts nothing")
        sent_at = utcnow() + timedelta(minutes=40)  # the phone came back online 40 minutes later
        await self.gateway_reports("Sent", when=sent_at)
        await self.db.refresh(invite)
        self.assertEqual(invite.sent_at, sent_at)
        self.assertEqual(invite.next_followup_at, sent_at + timedelta(minutes=5))

    async def test_7c_a_failed_or_unconfirmed_text_never_leads_to_a_we_texted_you_call(self):
        # A text that went out and then failed on the carrier counts as not sent.
        later_failed = await self.consented_invite(await self.new_lead(phone="+919800000042"))
        text = await self.text_for(later_failed)
        text.status = "failed"
        await self.db.commit()

        failed = await self.consented_invite(sent=False)
        with patch.object(sms_gateway, "send", new=AsyncMock(side_effect=SmsGatewayError(
                "SMSGate refused the message (check the phone number).", retryable=False))):
            await sms_outbox.tick()
        await self.db.refresh(failed)
        self.assertIsNone(failed.next_followup_at, "a failed text schedules nothing")

        pending = await self.consented_invite(await self.new_lead(phone="+919800000041"), sent=False)
        await self.gateway_reports("Processed")
        await self.db.refresh(pending)
        self.assertIsNone(pending.next_followup_at, "picked up by the phone is not sent")
        # Even if something marked them due, none may ring.
        for invite in (later_failed, failed, pending):
            await self.due(invite)

        placed, dial = self.dialler()
        self.assertEqual(await self.run_followups(dial), 0)
        self.assertEqual(placed, [])
        for invite, why in ((failed, "was not sent"), (pending, "never confirmed"), (later_failed, "was not sent")):
            await self.db.refresh(invite)
            self.assertIn(why, invite.error)
            self.assertIsNone(invite.next_followup_at)

    async def test_7d_follow_ups_are_off_until_switched_on(self):
        with patch.object(settings, "booking_followup_enabled", False):
            invite = await self.consented_invite()
            self.assertIsNone(invite.next_followup_at, "nothing is scheduled while switched off")
            shown = (await self.client.get(f"/bookings/leads/{invite.lead_id}")).json()["items"][0]
            self.assertIn("BOOKING_FOLLOWUP_ENABLED", shown["followupsOff"])
            await self.due(invite)  # scheduled before the switch was turned off
            placed, dial = self.dialler()
            self.assertEqual(await self.run_followups(dial), 0)
            self.assertEqual(placed, [])
        with patch.object(settings, "smsgate_webhook_signing_key", ""):
            self.assertIn("SMSGATE_WEBHOOK_SIGNING_KEY", booking.followups_off_reason(),
                          "no way to hear STOP means no automatic calls")

    async def test_8_do_not_call_stop_or_a_manual_stop_prevents_the_call(self):
        on_dnc = await self.due(await self.consented_invite(await self.new_lead(phone="+919800000011")))
        self.db.add(DoNotCall(tenant_id=self.tenant.id, phone="+919800000011", reason="test"))
        replied_stop = await self.due(await self.consented_invite(await self.new_lead(phone="+919800000012")))
        stopped = await self.due(await self.consented_invite(await self.new_lead(phone="+919800000013")))
        await self.db.commit()

        # The STOP arrives the only way it can in Cloud mode: the phone's signed webhook.
        response = await self.reply_webhook(self.received("9800000012", "STOP"))
        self.assertEqual(response.status_code, 200)
        response = await self.client.post(f"/bookings/{stopped.id}/stop")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["stage"], "stopped")

        placed, fake = self.dialler()
        self.assertEqual(await self.run_followups(fake), 0)
        self.assertEqual(placed, [])
        for invite, reason in ((on_dnc, "do_not_call"), (replied_stop, "opted_out"), (stopped, "manual")):
            await self.db.refresh(invite)
            self.assertEqual((invite.status, invite.stop_reason), ("stopped", reason))
        lead = await self.db.get(Lead, replied_stop.lead_id)
        await self.db.refresh(lead)
        self.assertEqual(lead.status, "do_not_call")
        self.assertEqual(await self.count(DoNotCall, DoNotCall.phone == "+919800000012"), 1)

    async def test_8b_only_a_signed_recent_webhook_from_our_phone_counts(self):
        invite = await self.consented_invite()
        for label, response in (
            ("unsigned", await self.client.post("/webhooks/sms/received", json=self.received("9800000001", "STOP"))),
            ("wrong key", await self.reply_webhook(self.received("9800000001", "STOP"), key="guessed")),
            ("replayed", await self.reply_webhook(self.received("9800000001", "STOP"), stamp=int(time.time()) - 900)),
        ):
            with self.subTest(label):
                self.assertEqual(response.status_code, 403)
        other_phone = await self.reply_webhook(self.received("9800000001", "STOP", device="SOMEONE-ELSE"))
        self.assertEqual(other_phone.status_code, 200)
        await self.db.refresh(invite)
        self.assertEqual(invite.status, "waiting", "none of those opted anyone out")
        self.assertEqual(await self.count(SmsMessage, SmsMessage.direction == "inbound"), 0)

    async def test_8c_replies_are_recorded_once_and_batches_are_read(self):
        invite = await self.consented_invite()
        chat = self.received("+919800000001", "Can we talk on Monday instead?", message_id="r1")
        self.assertEqual((await self.reply_webhook(chat)).status_code, 200)
        self.assertEqual((await self.reply_webhook(chat)).status_code, 200)  # the phone retried
        self.assertEqual(await self.count(SmsMessage, SmsMessage.direction == "inbound"), 1)
        await self.db.refresh(invite)
        self.assertEqual(invite.status, "waiting", "an ordinary reply opts nobody out")
        self.assertIsNotNone((await self.db.execute(select(Notification).where(
            Notification.type == "booking.reply"))).scalars().first())

        batch = {"deviceId": DEVICE, "event": "sms:batch:received", "id": "b1", "webhookId": "w1",
                 "payload": {"messages": [
                     {"messageId": "r2", "message": "ok", "sender": "9800000001"},
                     {"messageId": "r3", "message": "Stop", "sender": "9800000001"}]}}
        self.assertEqual((await self.reply_webhook(batch)).status_code, 200)
        await self.db.refresh(invite)
        self.assertEqual((invite.status, invite.stop_reason), ("stopped", "opted_out"))
        shown = (await self.client.get(f"/bookings/leads/{invite.lead_id}")).json()["items"][0]
        self.assertCountEqual([m["body"] for m in shown["sms"] if m["direction"] == "inbound"],
                              ["Can we talk on Monday instead?", "ok", "Stop"])
        settings_view = (await self.client.get("/bookings/settings")).json()
        self.assertIsNotNone(settings_view["lastReplyAt"])

    async def test_8d_a_silent_gateway_phone_pauses_the_follow_up(self):
        invite = await self.due(await self.consented_invite())
        placed, dial = self.dialler()
        self.assertEqual(await self.run_followups(dial, last_seen_minutes=180), 0)
        self.assertEqual(placed, [])
        await self.db.refresh(invite)
        self.assertEqual(invite.status, "paused")
        self.assertIn("STOP reply may not have reached us", invite.error)

    async def test_9_calendly_being_unreachable_pauses_the_follow_up(self):
        invite = await self.due(await self.consented_invite())
        placed, fake = self.dialler()
        self.assertEqual(await self.run_followups(fake, calendly_error=CalendlyError("Calendly answered 503.")), 0)
        self.assertEqual(placed, [])
        await self.db.refresh(invite)
        self.assertEqual(invite.status, "paused")
        self.assertIn("could not check Calendly", invite.error)
        self.assertGreater(invite.next_followup_at, utcnow() + timedelta(minutes=10))
        self.assertIsNotNone((await self.db.execute(select(Notification).where(
            Notification.type == "booking.paused"))).scalars().first())
        shown = (await self.client.get(f"/bookings/leads/{invite.lead_id}")).json()["items"][0]
        self.assertEqual((shown["stage"], shown["error"]), ("paused", invite.error))

        # Once Calendly answers again, the check runs and the call goes ahead.
        await self.due(invite)
        self.assertEqual(await self.run_followups(fake), 1)
        await self.db.refresh(invite)
        self.assertEqual((invite.status, invite.error), ("waiting", ""))

    async def test_10_a_gateway_failure_is_shown_and_never_called_sent(self):
        invite = await self.consented_invite(sent=False)
        sms = await self.text_for(invite)
        offline = AsyncMock(side_effect=SmsGatewayError("The Android gateway phone is offline or its queue is full.",
                                                        retryable=True, status=503))
        with patch.object(sms_gateway, "send", new=offline):
            for _ in range(sms_outbox.MAX_SUBMIT_ATTEMPTS):
                await sms_outbox.tick()
                await self.db.refresh(sms)
                sms.next_check_at = utcnow() - timedelta(seconds=1) if sms.status == "queued" else None
                await self.db.commit()
        await self.db.refresh(sms)
        await self.db.refresh(invite)
        self.assertEqual(sms.status, "failed")
        self.assertIn("offline", sms.last_error)
        self.assertIsNone(sms.sent_at)
        self.assertIsNone(invite.sent_at)
        self.assertIsNone(invite.next_followup_at)
        shown = (await self.client.get(f"/bookings/leads/{invite.lead_id}")).json()["items"][0]
        self.assertEqual((shown["sms"][0]["status"], shown["sentAt"]), ("failed", None))
        self.assertIn("offline", shown["sms"][0]["lastError"])
        self.assertNotIn("gateway-secret", str(shown))

        # A SIM with no service is explained, and a late report never moves backwards.
        self.assertIn("SIM may be inactive", sms_gateway.explain_failure("RESULT_ERROR_NO_SERVICE"))
        self.assertEqual(sms_gateway.advance("delivered", "sent"), "delivered")
        self.assertEqual(sms_gateway.advance("failed", "delivered"), "failed")
        self.assertEqual(sms_gateway.advance("queued", "processed"), "processed")

        # Wrong credentials fail at once rather than retrying for an hour.
        other = await self.consented_invite(await self.new_lead(phone="+919800000021"), sent=False)
        refused = AsyncMock(side_effect=SmsGatewayError("SMSGate rejected the username or password.",
                                                        retryable=False, status=401))
        with patch.object(sms_gateway, "send", new=refused):
            await sms_outbox.tick()
        other_sms = await self.text_for(other)
        await self.db.refresh(other_sms)
        self.assertEqual(other_sms.status, "failed")

        # A booked invite stays booked whatever the text does afterwards.
        other.status = "booked"
        other_sms.status, other_sms.provider_message_id, other_sms.next_check_at = "sent", other_sms.id, utcnow()
        await self.db.commit()
        with patch.object(sms_gateway, "get_state", new=AsyncMock(return_value=state("Failed", "timeout"))):
            await sms_outbox.tick()
        await self.db.refresh(other)
        self.assertEqual(other.status, "booked")

    async def test_11_two_schedulers_cannot_both_place_the_call(self):
        await self.due(await self.consented_invite())
        placed, fake = self.dialler(delay=0.2)
        patches = self.follow_up_env(fake)
        for p in patches:
            p.start()
        try:
            results = await asyncio.gather(booking.followup_tick(), booking.followup_tick(), return_exceptions=True)
        finally:
            for p in reversed(patches):
                p.stop()
        self.assertEqual(sum(r for r in results if isinstance(r, int)), 1)
        self.assertEqual(len(placed), 1)

        # A lease left behind by an instance that died is recovered after it expires.
        invite = await self.due(await self.consented_invite(await self.new_lead(phone="+919800000031")))
        invite.followup_lease_until = utcnow() + timedelta(minutes=5)
        await self.db.commit()
        self.assertEqual(await self.run_followups(fake), 0)
        invite.followup_lease_until = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        self.assertEqual(await self.run_followups(fake), 1)

    # ── 12: tenants ─────────────────────────────────────────────────────────

    async def test_12_another_workspace_cannot_see_or_touch_an_invite(self):
        invite = await self.consented_invite()
        sms = await self.text_for(invite)
        other = Tenant(name="Other workspace")
        self.db.add(other)
        await self.db.flush()
        intruder = User(tenant_id=other.id, name="Intruder", email="intruder@example.invalid",
                        password_hash="unused", role="owner")
        self.db.add(intruder)
        await self.db.commit()
        tokens = await start_session(self.db, intruder)
        await self.db.commit()
        headers = {"Authorization": f"Bearer {tokens['token']}"}
        for method, path in (("GET", f"/bookings/leads/{invite.lead_id}"),
                             ("GET", f"/bookings/calls/{invite.source_call_id}"),
                             ("GET", f"/bookings/sms/{sms.id}"),
                             ("POST", f"/bookings/{invite.id}/stop"),
                             ("POST", f"/bookings/{invite.id}/resend")):
            with self.subTest(path=path):
                response = await self.client.request(method, path, headers=headers)
                self.assertEqual(response.status_code, 404)
        await self.db.refresh(invite)
        self.assertEqual(invite.status, "waiting")
        self.assertEqual(await self.count(SmsMessage), 1)

        mine = (await self.client.get(f"/bookings/calls/{invite.source_call_id}")).json()["items"]
        self.assertEqual([i["id"] for i in mine], [invite.id])

    async def test_booked_meetings_are_listed_with_calendlys_details(self):
        invite = await self.consented_invite()
        event, invitee, start, _, fake = self.fake_calendly(invite)
        with fake:
            confirmed = await self.client.post(f"/public/booking/{invite.token}/scheduled",
                                               json={"eventUri": event, "inviteeUri": invitee})
        self.assertEqual(confirmed.status_code, 200)

        calendly.clear_cache()
        details = {"name": "30 Minute Meeting", "status": "active", "inviteeStatus": "active",
                   "startAt": iso(start), "endAt": iso(start + timedelta(minutes=30)),
                   "joinUrl": "https://meet.google.com/abc-defg-hij", "inviteeEmail": "rahul@acme.example"}
        with patch.object(calendly, "meeting_details", new=AsyncMock(return_value=details)):
            items = (await self.client.get("/bookings/meetings")).json()["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual((items[0]["leadName"], items[0]["joinUrl"], items[0]["status"]),
                         ("Rahul Sharma", "https://meet.google.com/abc-defg-hij", "scheduled"))

        with patch.object(calendly, "meeting_details", new=AsyncMock(return_value={**details, "status": "canceled"})):
            self.assertEqual((await self.client.get("/bookings/meetings")).json()["items"][0]["status"], "cancelled")

        with patch.object(calendly, "meeting_details", new=AsyncMock(side_effect=CalendlyError("down"))):
            shown = (await self.client.get("/bookings/meetings")).json()["items"][0]
        self.assertFalse(shown["detailsAvailable"])
        self.assertTrue(shown["startAt"].startswith(start.date().isoformat()), "the stored time is still shown")

        other = Tenant(name="Other")
        self.db.add(other)
        await self.db.flush()
        intruder = User(tenant_id=other.id, name="X", email="x@example.invalid", password_hash="unused", role="owner")
        self.db.add(intruder)
        await self.db.commit()
        tokens = await start_session(self.db, intruder)
        await self.db.commit()
        theirs = await self.client.get("/bookings/meetings", headers={"Authorization": f"Bearer {tokens['token']}"})
        self.assertEqual(theirs.json()["items"], [], "another workspace sees none of these")

    # ── settings ────────────────────────────────────────────────────────────

    async def test_settings_are_validated_against_the_connected_calendly(self):
        invite_stub = BookingInvite(token="t" * 32, created_at=utcnow(), phone="+10000000000")
        _, _, _, _, fake = self.fake_calendly(invite_stub)
        with fake:
            saved = await self.client.put("/bookings/settings", json={"eventUrl": EVENT_URL + "/",
                                                                       "followupMinutes": 5, "maxFollowupCalls": 1})
            self.assertEqual(saved.status_code, 200)
            self.assertEqual((saved.json()["eventUrl"], saved.json()["followupMinutes"]), (EVENT_URL, 5))
            foreign = await self.client.put("/bookings/settings",
                                            json={"eventUrl": "https://calendly.com/someone-else/15min"})
        self.assertEqual(foreign.status_code, 400)
        self.assertEqual((await self.client.put("/bookings/settings", json={"followupMinutes": 1})).status_code, 422)
        view = (await self.client.get("/bookings/settings")).json()
        self.assertTrue(view["ready"])
        self.assertIsNone(view["followupsOff"])
        self.assertTrue(view["repliesConfigured"] and view["devicePinned"])


if __name__ == "__main__":
    unittest.main()
