"""Live transfer to a person.

A prospect who asks for someone is put through only while that person is taking
transfers, the person must press 1 before the prospect is connected (so their own
voicemail can never take the call), and if nobody takes it the agent comes back
on the line instead of the prospect being hung up on.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No call is placed and no AI request is made: both are replaced.
"""
import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from sqlalchemy import select
from twilio.request_validator import RequestValidator

from app.config import settings
from app.models.db_models import Call, Notification, Tenant
from app.services import handoff
from app.services.voice_agent import build_context

NUMBER = "+919876543210"
CALL_SID = "CA" + "1" * 32
PERSON_LEG = "CA" + "2" * 32
HANDOFF = {"reply": "Of course, putting you through to Parva now.", "intent": "handoff",
           "is_objection": False, "callback_at": None}
BACK = {"reply": "Sorry, Parva can't take the call just now. What time suits you for a call back?",
        "intent": "continue", "is_objection": False, "callback_at": None}
IST_EVENING = datetime(2026, 10, 14, 16, 30, tzinfo=timezone.utc)  # 22:00 in India
IST_MORNING = datetime(2026, 10, 14, 4, 30, tzinfo=timezone.utc)   # 10:00 in India


class TransferFixture(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def live_call(self) -> Call:
        lead = await self.lead()
        lead.prospect_name, lead.company_name = "Asha", "Acme Logistics"
        lead.requirement_title = "Moving 8 TB of file shares to SharePoint"
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="outbound",
                    status="in_progress", to_number=lead.phone, from_number="+15550001111", language="en",
                    provider_call_sid=CALL_SID)
        self.tenant.handoff_number, self.tenant.handoff_name = NUMBER, "Parva"
        self.db.add(call)
        await self.db.commit()
        return call

    async def post(self, path: str, call: Call, form: dict, token: str = ""):
        """A request signed the way Twilio signs it."""
        query = f"call_id={call.id}"
        url = f"{settings.public_base_url.rstrip('/')}/api/v1/twilio{path}?{query}"
        headers = {"X-Twilio-Signature": RequestValidator(settings.twilio_auth_token).compute_signature(url, form)}
        if token:
            headers["I-Twilio-Idempotency-Token"] = token
        return await self.client.post(f"/twilio{path}?{query}", data=form, headers=headers)

    async def ask_for_a_person(self, call: Call):
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=HANDOFF)):
            return await self.post("/voice/turn", call, {"CallSid": CALL_SID,
                                                         "SpeechResult": "Can I talk to a real person please?"})

    async def transfer_result(self, call: Call, status: str, bridged: str, token: str = "", reply=BACK):
        with patch("app.routers.twilio_webhooks.agent_turn", new=AsyncMock(return_value=reply)):
            return await self.post("/voice/transfer/result", call,
                                   {"CallSid": CALL_SID, "DialCallStatus": status, "DialBridged": bridged}, token)

    async def kinds(self, call: Call) -> list:
        await self.db.refresh(call)
        return [t.get("kind") for t in call.transcript or [] if t.get("speaker") == "system"]


class TransferDecisionTests(TransferFixture):
    async def test_an_available_person_is_rung_and_the_prospect_kept_on_the_line(self):
        call = await self.live_call()
        response = await self.ask_for_a_person(call)
        self.assertEqual(response.status_code, 200)
        self.assertIn("<Dial", response.text)
        self.assertIn(NUMBER, response.text)
        self.assertIn("/voice/transfer/whisper", response.text, "the person is told who is waiting first")
        self.assertIn("/voice/transfer/result", response.text, "Twilio must hand the call back, taken or not")
        self.assertNotIn("<Hangup", response.text, "the prospect is not hung up on while it rings")
        await self.db.refresh(call)
        self.assertEqual(call.transfer_status, handoff.RINGING)
        self.assertIsNotNone(call.transferred_at)
        self.assertIn("transfer", await self.kinds(call))

    async def test_switched_off_means_no_transfer_and_no_promise_of_one(self):
        call = await self.live_call()
        self.tenant.handoff_available = False
        await self.db.commit()
        self.assertFalse((await build_context(self.db, call)).can_transfer,
                         "the agent must not tell the prospect it is putting them through")
        response = await self.ask_for_a_person(call)
        self.assertNotIn("<Dial", response.text)
        self.assertIn("<Hangup", response.text)
        await self.db.refresh(call)
        self.assertIsNone(call.transfer_status)

    async def test_outside_transfer_hours_nobody_is_rung(self):
        call = await self.live_call()
        self.tenant.handoff_hours = {"start": "09:00", "end": "18:00", "timezone": "Asia/Kolkata"}
        await self.db.commit()
        with patch("app.services.handoff.utcnow", return_value=IST_EVENING):
            self.assertEqual(handoff.availability(self.tenant).reason, "outside_hours")
            response = await self.ask_for_a_person(call)
        self.assertNotIn("<Dial", response.text)
        with patch("app.services.handoff.utcnow", return_value=IST_MORNING):
            self.assertTrue(handoff.availability(self.tenant).available)

    async def test_the_agent_names_the_person_it_puts_them_through_to(self):
        call = await self.live_call()
        party = (await build_context(self.db, call)).handoff_party
        self.assertTrue(party.startswith("Parva from "), party)


class ScreeningTests(TransferFixture):
    async def test_the_person_hears_who_is_waiting_and_is_asked_to_press_1(self):
        call = await self.live_call()
        await self.ask_for_a_person(call)
        response = await self.post("/voice/transfer/whisper", call,
                                   {"CallSid": PERSON_LEG, "ParentCallSid": CALL_SID})
        self.assertEqual(response.status_code, 200)
        for expected in ("<Gather", 'numDigits="1"', "Asha", "Acme Logistics", "SharePoint", "Press 1",
                         "/voice/transfer/accept"):
            self.assertIn(expected, response.text)

    async def test_only_pressing_1_connects_the_prospect(self):
        call = await self.live_call()
        taken = await self.post("/voice/transfer/accept", call,
                                {"CallSid": PERSON_LEG, "ParentCallSid": CALL_SID, "Digits": "1"})
        self.assertNotIn("<Hangup", taken.text, "finishing this document is what connects the two")
        for digits in ("2", ""):
            with self.subTest(digits=digits):
                refused = await self.post("/voice/transfer/accept", call,
                                          {"CallSid": PERSON_LEG, "ParentCallSid": CALL_SID, "Digits": digits})
                self.assertIn("<Hangup", refused.text)

    async def test_an_unsigned_request_naming_another_call_is_refused(self):
        call = await self.live_call()
        response = await self.client.post(f"/twilio/voice/transfer/whisper?call_id={call.id}",
                                          data={"CallSid": PERSON_LEG, "ParentCallSid": "CA" + "9" * 32})
        self.assertEqual(response.status_code, 403)


class ResultTests(TransferFixture):
    async def test_a_taken_transfer_ends_the_call_cleanly(self):
        call = await self.live_call()
        await self.ask_for_a_person(call)
        response = await self.transfer_result(call, "completed", "true")
        self.assertIn("<Hangup", response.text)
        await self.db.refresh(call)
        self.assertEqual(call.transfer_status, handoff.CONNECTED)
        self.assertIn("transfer_connected", await self.kinds(call))

    async def test_when_nobody_takes_it_the_agent_comes_back_on_the_line(self):
        call = await self.live_call()
        await self.ask_for_a_person(call)
        # The person's voicemail answered, or they let it ring without pressing 1.
        response = await self.transfer_result(call, "completed", "false")
        self.assertIn("<Gather", response.text, "the agent listens to the prospect again")
        self.assertIn("call back", response.text)
        self.assertNotIn("<Dial", response.text)
        await self.db.refresh(call)
        self.assertEqual(call.transfer_status, "declined")
        self.assertEqual(await self.kinds(call), ["transfer", "transfer_failed"])
        self.assertEqual(call.transcript[-1]["speaker"], "agent")
        missed = (await self.db.execute(select(Notification).where(
            Notification.tenant_id == self.tenant.id, Notification.type == "call.transfer_missed"))).scalars().all()
        self.assertEqual(len(missed), 1, "the person learns they missed someone who asked for them")

    async def test_no_answer_and_busy_are_named_as_such(self):
        for status, expected in (("no-answer", "not_answered"), ("busy", "busy"), ("failed", "failed")):
            with self.subTest(status=status):
                self.assertEqual(handoff.result_status(status, "false"), expected)
        self.assertEqual(handoff.result_status("completed", None), handoff.CONNECTED,
                         "a request without DialBridged falls back to the dial status")

    async def test_a_prospect_is_put_through_at_most_once_per_call(self):
        call = await self.live_call()
        await self.ask_for_a_person(call)
        await self.transfer_result(call, "no-answer", "false")
        await self.db.refresh(call)  # the webhook wrote it in its own session
        self.assertEqual(call.transfer_status, "not_answered")
        self.assertFalse((await build_context(self.db, call)).can_transfer)
        response = await self.ask_for_a_person(call)  # asks again
        self.assertNotIn("<Dial", response.text, "not left on hold a second time for nobody")

    async def test_a_repeated_result_changes_nothing(self):
        call = await self.live_call()
        await self.ask_for_a_person(call)
        first = await self.transfer_result(call, "no-answer", "false", token="tok-1")
        await self.db.refresh(call)
        length = len(call.transcript)
        again = await self.transfer_result(call, "no-answer", "false", token="tok-1")
        await self.db.refresh(call)
        self.assertEqual(len(call.transcript), length, "a retried webhook adds nothing")
        self.assertEqual(first.text, again.text)


class AvailabilityTests(TransferFixture):
    def test_hours_that_run_past_midnight(self):
        tenant = Tenant(name="Night shift", handoff_number=NUMBER, handoff_available=True,
                                 handoff_hours={"start": "20:00", "end": "02:00", "timezone": "Asia/Kolkata"})
        self.assertTrue(handoff.availability(tenant, IST_EVENING).available)
        self.assertFalse(handoff.availability(tenant, IST_MORNING).available)

    def test_bad_hours_are_refused_in_words(self):
        for hours in ({"start": "9am", "end": "18:00"}, {"start": "09:00", "end": "09:00"}):
            with self.subTest(hours=hours):
                with self.assertRaises(ValueError):
                    handoff.clean_hours(hours)
        self.assertIsNone(handoff.clean_hours(None))

    async def test_settings_save_and_report_whether_transfers_are_on_now(self):
        response = await self.client.put("/workspace/telephony", json={
            "mode": "platform", "handoffNumber": NUMBER, "handoffName": "Parva", "handoffAvailable": True,
            "handoffHours": {"start": "00:00", "end": "23:59", "timezone": "Asia/Kolkata"}})
        self.assertEqual(response.status_code, 200, response.text)
        state = (await self.client.get("/workspace/telephony")).json()["handoff"]
        self.assertEqual(state["name"], "Parva")
        self.assertEqual(state["hours"]["start"], "00:00")
        bad = await self.client.put("/workspace/telephony", json={
            "mode": "platform", "handoffHours": {"start": "25:00", "end": "18:00"}})
        self.assertEqual(bad.status_code, 400)

    async def test_the_one_tap_switch(self):
        self.tenant.handoff_number = None
        await self.db.commit()
        refused = await self.client.put("/workspace/handoff/availability", json={"available": True})
        self.assertEqual(refused.status_code, 400, "there is nobody to put calls through to yet")
        self.tenant.handoff_number = NUMBER
        await self.db.commit()
        off = await self.client.put("/workspace/handoff/availability", json={"available": False})
        self.assertEqual(off.status_code, 200)
        self.assertFalse(off.json()["handoffAvailable"])
        self.assertEqual(off.json()["handoff"]["reason"], "switched_off")


if __name__ == "__main__":
    unittest.main()
