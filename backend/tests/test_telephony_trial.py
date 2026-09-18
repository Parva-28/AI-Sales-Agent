"""Placing calls from a Twilio trial account.

A trial refuses most optional call parameters with "trial accounts have limited
parameter access" — verified against a live trial on 18 Sep 2026. The app falls
back to the subset a trial accepts rather than failing the call, and says which
features are lost.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No call is placed: the Twilio client is replaced.
"""
import unittest
from unittest.mock import MagicMock, patch

import test_billing_campaign_safety as fixtures
from twilio.base.exceptions import TwilioRestException

from app.models.db_models import Call
from app.services import telephony

TRIAL_REFUSAL = TwilioRestException(
    status=400, uri="/Calls.json",
    msg="Unable to create record: Invalid or disallowed parameters provided - trial accounts have "
        "limited parameter access, upgrade your account to unlock full functionality",
)
BLOCKED_ON_TRIAL = {"method", "status_callback_method", "machine_detection", "machine_detection_timeout",
                    "timeout", "record", "recording_status_callback", "recording_status_callback_method"}


class TrialCallTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    def setUp(self):
        telephony._trial_limited = False  # Each test starts without the cached finding.

    def tearDown(self):
        telephony._trial_limited = False

    async def call_row(self) -> Call:
        call = Call(tenant_id=self.tenant.id, to_number="+12025550123", direction="outbound",
                    channel="phone", status="queued")
        self.db.add(call)
        await self.db.flush()
        return call

    def twilio_client(self, *, refuse_full: bool):
        """A stand-in Twilio client that refuses the full parameter set like a trial does."""
        attempts = []

        def create(**kwargs):
            attempts.append(kwargs)
            if refuse_full and BLOCKED_ON_TRIAL & set(kwargs):
                raise TRIAL_REFUSAL
            created = MagicMock()
            created.sid = "CA_test_sid"
            return created

        client = MagicMock()
        client.calls.create.side_effect = create
        return client, attempts

    async def place(self, client, voicemail_detection=False):
        call = await self.call_row()
        with patch.object(telephony, "Client", return_value=client), \
                patch.object(telephony.settings, "public_base_url", "https://example.invalid"), \
                patch.object(telephony.settings, "twilio_account_sid", "AC_test"), \
                patch.object(telephony.settings, "twilio_auth_token", "token"), \
                patch.object(telephony.settings, "twilio_phone_number", "+15005550006"), \
                patch.object(telephony.settings, "platform_call_allowlist", ""):
            return await telephony.place_call(self.tenant, call, voicemail_detection)

    async def test_a_paid_account_gets_recording_and_voicemail_detection(self):
        client, attempts = self.twilio_client(refuse_full=False)
        sid = await self.place(client, voicemail_detection=True)
        self.assertEqual(sid, "CA_test_sid")
        self.assertEqual(len(attempts), 1, "no retry should be needed")
        self.assertTrue(attempts[0]["record"])
        self.assertEqual(attempts[0]["machine_detection"], "DetectMessageEnd")
        self.assertFalse(telephony.trial_limited())

    async def test_a_trial_account_still_places_the_call(self):
        client, attempts = self.twilio_client(refuse_full=True)
        sid = await self.place(client)
        self.assertEqual(sid, "CA_test_sid", "the call must go out rather than failing")
        self.assertEqual(len(attempts), 2, "one refused attempt, then the reduced one")
        self.assertFalse(BLOCKED_ON_TRIAL & set(attempts[1]), "the retry must drop every refused parameter")

    async def test_the_reduced_call_keeps_what_the_agent_needs(self):
        client, attempts = self.twilio_client(refuse_full=True)
        await self.place(client)
        reduced = attempts[1]
        self.assertIn("/voice/answer", reduced["url"], "the agent's script must still be fetched from us")
        self.assertIn("/voice/status", reduced["status_callback"], "we must still learn how the call ended")
        self.assertEqual(reduced["to"], "+12025550123")

    async def test_the_trial_finding_is_remembered(self):
        client, attempts = self.twilio_client(refuse_full=True)
        await self.place(client)
        self.assertTrue(telephony.trial_limited())
        await self.place(client)
        self.assertEqual(len(attempts), 3, "the second call should not repeat the doomed attempt")
        self.assertFalse(BLOCKED_ON_TRIAL & set(attempts[2]))

    async def test_the_workspace_is_told_what_it_loses(self):
        client, _ = self.twilio_client(refuse_full=True)
        self.assertEqual(telephony.telephony_status(self.tenant)["limitations"], [])
        await self.place(client)
        limitations = telephony.telephony_status(self.tenant)["limitations"]
        self.assertTrue(any("recording" in text.lower() for text in limitations))
        self.assertTrue(any("voicemail" in text.lower() for text in limitations))

    async def test_other_twilio_errors_are_not_swallowed(self):
        """Only the trial-parameter refusal triggers a retry."""
        client = MagicMock()
        client.calls.create.side_effect = TwilioRestException(
            status=400, uri="/Calls.json", msg="The 'To' number is not a valid phone number.")
        with self.assertRaises(telephony.TelephonyError) as raised:
            await self.place(client)
        self.assertIn("not a valid phone number", str(raised.exception))
        self.assertEqual(client.calls.create.call_count, 1, "a real error must not be retried")
        self.assertFalse(telephony.trial_limited())


if __name__ == "__main__":
    unittest.main()
