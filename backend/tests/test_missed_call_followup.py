"""Missed-call follow-up: retries, one email and one SMS per attempt, and callbacks by SMS.

Run from backend: .venv/Scripts/python -m unittest tests.test_missed_call_followup -v
No call is placed, no text or email leaves, and no AI request is made.
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from zoneinfo import ZoneInfo

import test_billing_campaign_safety as fixtures

from sqlalchemy import select

from app.config import settings
from app.models.db_models import (BackgroundJob, Call, CampaignLead, ContactPlan, DoNotCall, EmailMessage, Lead,
                                  SmsMessage, Tenant)
from app.services import followup
from app.services.campaign_engine import handle_status

IST = ZoneInfo("Asia/Kolkata")
# Saturday 26 Sep 2026, 10:00 in India: inside calling hours, which apply every day.
NOW = datetime(2026, 9, 26, 10, 0, tzinfo=IST).astimezone(timezone.utc)
PHONE = "+919876543210"

SMS_ON = dict(smsgate_enabled=True, smsgate_username="u", smsgate_password="p", smsgate_device_id="dev1",
              smsgate_webhook_signing_key="k", followup_sms_ai_parse=False)
EMAIL_ON = dict(resend_api_key="re_test_only", resend_from_email="onboarding@resend.dev")


def ist(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 9, day, hour, minute, tzinfo=IST).astimezone(timezone.utc)


class PolicyTests(unittest.TestCase):
    def test_each_outcome_waits_its_own_interval(self):
        self.assertEqual(followup.retry_time(followup.BUSY, NOW), ist(26, 10, 15))
        self.assertEqual(followup.retry_time(followup.NO_ANSWER, NOW), ist(26, 10, 30))
        self.assertEqual(followup.retry_time(followup.UNREACHABLE, NOW), ist(26, 11, 0))

    def test_a_retry_after_hours_moves_to_the_next_morning(self):
        evening = ist(26, 18, 50)
        self.assertEqual(followup.retry_time(followup.BUSY, evening), ist(27, 9, 0),
                         "19:05 is outside 09:00-19:00, so the next allowed time is 09:00 the next day")
        self.assertEqual(followup.retry_time(followup.UNREACHABLE, ist(26, 2, 0)), ist(26, 9, 0))

    def test_reading_replies(self):
        cases = {
            "Can we talk later?": "later", "In 20 minutes": "time", "At 3 PM": "time",
            "Tomorrow morning": "day", "Make it 4 PM instead": "time", "Email me instead": "email_instead",
            "Stop": "stop", "STOP": "stop", "wrong number": "wrong_number", "not interested": "not_interested",
            "yes": "yes", "sun lo": "unclear",
        }
        for text, intent in cases.items():
            self.assertEqual(followup.read_reply(text).intent, intent, text)
        self.assertEqual(followup.read_reply("in 20 minutes").minutes, 20)
        self.assertEqual(followup.read_reply("call me in an hour").minutes, 60)
        reading = followup.read_reply("At 3 PM")
        self.assertEqual((reading.hour, reading.meridiem, reading.explicit), (3, "pm", True))


class FollowupTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def a_lead(self, email="prospect@example.com", phone=PHONE, tenant=None, **kw) -> Lead:
        fields = {"status": "in_campaign", "prospect_name": "Asha Rao", "requirement_title": "Website redesign", **kw}
        lead = Lead(tenant_id=(tenant or self.tenant).id, phone=phone, email=email, dedupe_key=uuid4().hex, **fields)
        self.db.add(lead)
        await self.db.flush()
        return lead

    async def a_call(self, lead: Lead, **kw) -> Call:
        fields = {"status": "queued", **kw}
        call = Call(tenant_id=lead.tenant_id, lead_id=lead.id, channel="phone", direction="outbound",
                    to_number=lead.phone, provider_call_sid="CA" + uuid4().hex, **fields)
        self.db.add(call)
        await self.db.flush()
        return call

    async def texts(self, lead: Lead, direction="outbound") -> list[SmsMessage]:
        return list((await self.db.execute(select(SmsMessage).where(
            SmsMessage.lead_id == lead.id, SmsMessage.direction == direction)
            .order_by(SmsMessage.created_at))).scalars())

    async def emails(self, lead: Lead) -> list[EmailMessage]:
        return list((await self.db.execute(select(EmailMessage).where(EmailMessage.lead_id == lead.id))).scalars())

    async def plan(self, lead: Lead) -> ContactPlan:
        plan = await followup.get_plan(self.db, lead.tenant_id, lead.id)
        await self.db.refresh(plan)
        return plan

    def clock(self):
        return patch.multiple("app.services.call_analysis", utcnow=lambda: NOW), \
            patch("app.services.followup.utcnow", return_value=NOW)

    async def finish(self, call: Call, status: str, **kw):
        a, b = self.clock()
        with a, b, patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            await handle_status(self.db, call, status, 0, None, **kw)
        await self.db.flush()

    # ── Retries and messages after a missed call ──

    async def test_busy_schedules_a_15_minute_retry_and_one_sms_and_email(self):
        lead = await self.a_lead()
        call = await self.a_call(lead)
        await self.finish(call, "busy")
        self.assertEqual(call.contact_outcome, followup.BUSY)
        self.assertEqual(call.next_retry_at, ist(26, 10, 15))
        texts, emails = await self.texts(lead), await self.emails(lead)
        self.assertEqual(len(texts), 1)
        self.assertEqual(len(emails), 1)
        self.assertIn("line was busy", texts[0].body)
        self.assertIn("10:15 AM IST, Sat 26 Sep", texts[0].body, "the SMS names the real next attempt")
        self.assertIn("Regression fixture", texts[0].body, "signed with the lead's own account")
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.retry_reason), ("retry_scheduled", followup.BUSY))

    async def test_a_repeated_webhook_sends_nothing_twice(self):
        lead = await self.a_lead()
        call = await self.a_call(lead)
        await self.finish(call, "no-answer")
        await self.finish(call, "no-answer")  # Twilio retrying its callback
        a, b = self.clock()
        with a, b, patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            await followup.after_attempt(self.db, call, None, None)  # even run again directly
        await self.db.flush()
        self.assertEqual(call.next_retry_at, ist(26, 10, 30))
        self.assertEqual(len(await self.texts(lead)), 1)
        self.assertEqual(len(await self.emails(lead)), 1)

    async def test_campaign_unreachable_waits_an_hour(self):
        lead = await self.a_lead()
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id,
                          status="calling", attempts=1)
        self.db.add(cl)
        await self.db.flush()
        call = await self.a_call(lead, campaign_id=self.campaign.id, campaign_lead_id=cl.id)
        self.campaign.window_start, self.campaign.window_end = "09:00", "19:00"
        self.campaign.respect_lead_timezone, self.campaign.default_timezone = False, "Asia/Kolkata"
        await self.finish(call, "failed")
        self.assertEqual(call.contact_outcome, followup.UNREACHABLE)
        self.assertEqual((cl.status, cl.outcome), ("failed", "unreachable"))
        # Saturday: the campaign's own window is weekdays only, so its next opening wins.
        self.assertEqual(cl.next_attempt_at, ist(28, 9, 0))
        self.assertIn("did not go through", (await self.texts(lead))[0].body, "never claims the phone rang")

    async def test_an_invalid_number_is_not_retried_or_messaged(self):
        lead = await self.a_lead()
        call = await self.a_call(lead)
        await self.finish(call, "failed", sip_code="404")
        self.assertEqual(call.contact_outcome, followup.INVALID)
        self.assertIsNone(call.next_retry_at)
        self.assertEqual(await self.texts(lead), [])
        self.assertEqual(await self.emails(lead), [])
        self.assertEqual((await self.plan(lead)).stop_reason, "invalid_number")

    async def test_completed_with_only_a_greeting_is_not_a_conversation(self):
        lead = await self.a_lead()
        call = await self.a_call(lead, started_at=NOW - timedelta(seconds=20),
                                 transcript=[{"speaker": "agent", "text": "Hi, this is Rizzon from..."},
                                             {"speaker": "prospect", "text": "Hello? Who is this?"}])
        await self.finish(call, "completed")
        self.assertEqual(call.contact_outcome, followup.ENDED_EARLY)
        jobs = (await self.db.execute(select(BackgroundJob))).scalars().all()
        self.assertEqual(jobs, [], "a greeting must not be analysed as a conversation")
        self.assertIsNone(call.next_retry_at, "ask for a time instead of ringing straight back")
        self.assertEqual((await self.plan(lead)).state, "awaiting_reply")
        self.assertIn("What time suits you?", (await self.texts(lead))[0].body)

    async def test_a_real_conversation_cancels_pending_retries(self):
        lead = await self.a_lead()
        earlier = await self.a_call(lead, status="no_answer", next_retry_at=NOW + timedelta(minutes=30))
        call = await self.a_call(lead, started_at=NOW, agent_outcome="end", transcript=[
            {"speaker": "agent", "text": "Hello, this is Rizzon."},
            {"speaker": "prospect", "text": "Yes tell me, we are planning a new website this quarter"},
            {"speaker": "agent", "text": "Great, thank you. Goodbye!", "end": True}])
        await self.finish(call, "completed")
        self.assertEqual(call.contact_outcome, followup.CONVERSATION)
        await self.db.refresh(earlier)
        self.assertIsNone(earlier.next_retry_at)
        self.assertEqual((await self.plan(lead)).state, "done")
        self.assertEqual(await self.texts(lead), [], "no missed-call message after a conversation")

    async def test_missing_email_does_not_block_sms_and_no_sms_setup_does_not_block_email(self):
        no_email = await self.a_lead(email=None)
        call = await self.a_call(no_email)
        await self.finish(call, "no-answer")
        self.assertEqual(len(await self.texts(no_email)), 1)
        self.assertEqual(await self.emails(no_email), [])
        self.assertIn("No email address", (await self.plan(no_email)).note)

        lead = await self.a_lead(phone="+919876500001")
        call = await self.a_call(lead)
        a, b = self.clock()
        with a, b, patch.multiple(settings, **EMAIL_ON, smsgate_enabled=False):
            await handle_status(self.db, call, "no-answer", 0, None)
            view = await followup.view(self.db, lead)
        self.assertEqual(await self.texts(lead), [])
        self.assertEqual(len(await self.emails(lead)), 1)
        self.assertFalse(view["sms"]["available"])
        self.assertIn("not set up", view["sms"]["reason"])
        self.assertIn("onboarding@resend.dev", view["email"]["warning"] or "")

    async def test_the_card_shows_the_recovery_email_when_that_was_the_email_sent(self):
        lead = await self.a_lead()
        call = await self.a_call(lead)
        await self.finish(call, "no-answer")
        # The follow-up email queued above took its created_at from the real clock (a column
        # default the test clock cannot reach), which made it look newer than the recovery
        # email below whenever the suite ran after NOW. Put it at the test's own time.
        for queued in await self.emails(lead):
            queued.created_at = NOW
        self.db.add(EmailMessage(tenant_id=self.tenant.id, lead_id=lead.id, direction="outbound",
                                 message_type="recovery_initial", to_email=lead.email, subject="About your requirement",
                                 delivery_status="sent", idempotency_key="rcv-test", sent_at=NOW + timedelta(minutes=1),
                                 created_at=NOW + timedelta(minutes=1)))
        await self.db.flush()
        with patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            view = await followup.view(self.db, lead)
        self.assertEqual((view["email"]["latest"]["kind"], view["email"]["latest"]["status"]), ("recovery", "sent"))

    # ── The dial gate ──

    async def test_gate_enforces_hours_daily_limit_and_one_call_at_a_time(self):
        lead = await self.a_lead()
        with patch("app.services.followup.utcnow", return_value=NOW):
            gate = await followup.dial_gate(self.db, lead, ist(26, 20, 0))
            self.assertEqual((gate.reason, gate.retry_at), ("outside_calling_hours", ist(27, 9, 0)))
            for minutes in (0, 20, 40):
                await self.a_call(lead, status="no_answer", created_at=ist(26, 9, minutes))
            gate = await followup.dial_gate(self.db, lead, NOW)
            self.assertEqual((gate.reason, gate.retry_at), ("daily_limit", ist(27, 9, 0)))
            callback = await self.a_call(lead, status="no_answer", created_at=ist(26, 9, 50), dial_purpose="callback")
            self.assertEqual(await followup.attempts_today(self.db, self.tenant.id, lead.id, NOW), 3,
                             "a callback the prospect asked for is not an automatic attempt")
            callback.status = "ringing"
            gate = await followup.dial_gate(self.db, lead, NOW, requested=True)
            self.assertEqual(gate.reason, "call_in_progress")

    # ── Replies by SMS ──

    async def texted(self, **kw) -> tuple[Lead, ContactPlan, Call]:
        lead = await self.a_lead(**kw)
        call = await self.a_call(lead)
        await self.finish(call, "no-answer")
        return lead, await self.plan(lead), call

    async def reply(self, text: str, message_id=None, at=NOW, sender="9876543210"):
        with patch("app.services.followup.utcnow", return_value=at), patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            result = await followup.apply_inbound_sms(self.db, sender, text, message_id or uuid4().hex,
                                                      received_at=at.isoformat())
        await self.db.flush()
        return result

    async def test_talk_later_pauses_the_retry_and_asks_for_a_time(self):
        lead, plan, call = await self.texted()
        taken, replies = await self.reply("Can we talk later?")
        self.assertEqual(taken, {self.tenant.id})
        await self.db.refresh(call)
        self.assertIsNone(call.next_retry_at, "the default retry is paused")
        self.assertEqual((await self.plan(lead)).state, "awaiting_reply")
        self.assertIn("What time suits you?", (await self.texts(lead))[-1].body)
        self.assertEqual(len(replies), 1)

    async def test_in_20_minutes_replaces_the_default_retry(self):
        lead, plan, call = await self.texted()
        await self.reply("In 20 minutes")
        await self.db.refresh(call)
        plan = await self.plan(lead)
        self.assertIsNone(call.next_retry_at)
        self.assertEqual((plan.state, plan.next_attempt_at, plan.next_source),
                         ("callback_scheduled", NOW + timedelta(minutes=20), "lead_requested"))
        self.assertIn("10:20 AM IST, Sat 26 Sep", (await self.texts(lead))[-1].body)

    async def test_at_3_pm_then_make_it_4_pm_replaces_the_callback(self):
        lead, _, _ = await self.texted()
        await self.reply("At 3 PM")
        self.assertEqual((await self.plan(lead)).next_attempt_at, ist(26, 15, 0))
        await self.reply("Make it 4 PM instead")
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.next_attempt_at), ("callback_scheduled", ist(26, 16, 0)))
        self.assertTrue((await self.texts(lead))[-1].body.startswith("Updated"))
        plans = (await self.db.execute(select(ContactPlan).where(ContactPlan.lead_id == lead.id))).scalars().all()
        self.assertEqual(len(plans), 1, "one callback per lead, replaced rather than added")

    async def test_a_past_or_after_hours_time_gets_an_alternative_not_a_confirmation(self):
        lead, _, _ = await self.texted()
        await self.reply("at 3 pm", at=ist(26, 16, 0))
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.proposed_at, plan.next_attempt_at),
                         ("awaiting_confirmation", ist(27, 15, 0), None))
        self.assertIn("already passed", (await self.texts(lead))[-1].body)
        await self.reply("YES", at=ist(26, 16, 1))
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.next_attempt_at), ("callback_scheduled", ist(27, 15, 0)))

        await self.reply("call me at 8 pm", at=ist(26, 16, 2))
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.proposed_at), ("awaiting_confirmation", ist(27, 9, 0)))
        self.assertIn("We call only between 9 AM-7 PM IST", (await self.texts(lead))[-1].body)

    async def test_tomorrow_morning_asks_for_a_time_then_books_it(self):
        lead, _, _ = await self.texted()
        await self.reply("Tomorrow morning")
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.pending_day, plan.pending_part), ("awaiting_reply", "2026-09-27", "morning"))
        self.assertIn("what time tomorrow morning", (await self.texts(lead))[-1].body)
        await self.reply("10:30")
        plan = await self.plan(lead)
        self.assertEqual((plan.state, plan.next_attempt_at), ("callback_scheduled", ist(27, 10, 30)))

    async def test_email_instead_pauses_calls_and_emails(self):
        lead, _, call = await self.texted()
        await self.reply("Email me instead")
        await self.db.refresh(call)
        self.assertIsNone(call.next_retry_at)
        self.assertEqual((await self.plan(lead)).state, "email_only")
        self.assertEqual(len(await self.emails(lead)), 2, "the missed-call email and the one they asked for")

    async def test_stop_cancels_everything_pending(self):
        lead, _, call = await self.texted()
        await self.reply("STOP")
        await self.db.refresh(call)
        await self.db.refresh(lead)
        self.assertIsNone(call.next_retry_at)
        self.assertEqual(lead.status, "do_not_call")
        self.assertEqual((await self.plan(lead)).state, "stopped")
        dnc = (await self.db.execute(select(DoNotCall).where(DoNotCall.tenant_id == self.tenant.id))).scalars().all()
        self.assertEqual(len(dnc), 1)
        email = (await self.emails(lead))[0]
        self.assertEqual(email.delivery_status, "failed", "a queued email does not leave after STOP")
        self.assertEqual(len(await self.texts(lead)), 1, "no reply is texted to someone who said STOP")

    async def test_a_repeated_sms_webhook_is_handled_once(self):
        lead, _, _ = await self.texted()
        await self.reply("In 20 minutes", message_id="m-1")
        await self.reply("In 20 minutes", message_id="m-1")
        self.assertEqual(len(await self.texts(lead, "inbound")), 1)
        self.assertEqual(len(await self.texts(lead)), 2, "the follow-up and one confirmation")
        with patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            view = await followup.view(self.db, lead)
        self.assertEqual([m["direction"] for m in view["smsThread"]], ["outbound", "inbound", "outbound"],
                         "the whole SMS conversation, oldest first")

    async def test_an_ambiguous_sender_changes_nothing(self):
        lead, _, call = await self.texted()
        other = await self.a_lead(prospect_name="Other person")
        other_call = await self.a_call(other)
        await self.finish(other_call, "no-answer")  # the same number, a second lead
        taken, replies = await self.reply("In 20 minutes")
        self.assertEqual(replies, [])
        for plan in (await self.plan(lead), await self.plan(other)):
            self.assertEqual(plan.state, "retry_scheduled")

    async def test_a_shared_demo_phone_answers_the_lead_texted_last(self):
        first, _, _ = await self.texted()
        second = await self.a_lead(prospect_name="Second company")
        call = await self.a_call(second)
        later = NOW + timedelta(minutes=5)
        with patch.multiple("app.services.call_analysis", utcnow=lambda: later),                 patch("app.services.followup.utcnow", return_value=later), patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            await handle_status(self.db, call, "no-answer", 0, None)
        await self.reply("In 20 minutes", at=later + timedelta(minutes=1))
        self.assertEqual((await self.plan(second)).state, "callback_scheduled", "the thread's last text was theirs")
        self.assertEqual((await self.plan(first)).state, "retry_scheduled", "the earlier lead is untouched")

    async def test_a_phone_shared_across_workspaces_answers_the_workspace_that_texted_last(self):
        """Seen on 26 Sep 2026: the team's one phone was on leads in several workspaces,
        so every reply was 'ambiguous' and the time a prospect sent got no answer."""
        other_tenant = Tenant(name="Another workspace")
        self.db.add(other_tenant)
        await self.db.flush()
        theirs = await self.a_lead(tenant=other_tenant)  # the same phone number
        await self.finish(await self.a_call(theirs), "busy")
        later = NOW + timedelta(minutes=5)
        mine = await self.a_lead(prospect_name="Mine")
        call = await self.a_call(mine)
        with patch.multiple("app.services.call_analysis", utcnow=lambda: later),                 patch("app.services.followup.utcnow", return_value=later), patch.multiple(settings, **SMS_ON, **EMAIL_ON):
            await handle_status(self.db, call, "no-answer", 0, None)
        taken, replies = await self.reply("At 3 PM", at=later + timedelta(minutes=1))
        self.assertEqual(len(replies), 1, "the prospect gets an answer")
        self.assertEqual((await self.plan(mine)).state, "callback_scheduled")
        self.assertEqual((await self.plan(theirs)).state, "retry_scheduled", "the other workspace is untouched")

    async def test_workspaces_are_isolated(self):
        other_tenant = Tenant(name="Another workspace")
        self.db.add(other_tenant)
        await self.db.flush()
        theirs = await self.a_lead(tenant=other_tenant, phone="+919812345678")
        their_call = await self.a_call(theirs)
        await self.finish(their_call, "busy")
        lead, _, _ = await self.texted()
        await self.reply("At 3 PM")
        self.assertEqual((await self.plan(theirs)).state, "retry_scheduled", "another account's lead is untouched")
        self.assertEqual((await self.plan(lead)).state, "callback_scheduled")
        await self.db.commit()
        response = await self.client.get(f"/leads/{theirs.id}/followup")
        self.assertEqual(response.status_code, 404)
        response = await self.client.get(f"/leads/{lead.id}/followup")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nextSource"], "lead_requested")

    # ── Paused automatic calling ──

    async def test_paused_calling_dials_nothing_and_expires_the_backlog(self):
        from app.services import campaign_engine

        lead, _, call = await self.texted()  # an automatic retry due at 10:30
        other = await self.a_lead(phone="+919876500009")
        fresh = await self.a_call(other, status="busy", next_retry_at=NOW)  # due just now
        await self.db.commit()
        dial = AsyncMock(return_value="CA-test")
        later = ist(26, 12, 0)  # the 10:30 retry is 90 minutes overdue; the 10:00 one too
        fresh.next_retry_at = later - timedelta(minutes=10)
        await self.db.commit()
        with patch.object(settings, "automatic_calls_paused", True),                 patch("app.services.campaign_engine.utcnow", return_value=later),                 patch("app.services.campaign_engine.place_call", dial):
            await campaign_engine.tick()
        dial.assert_not_called()
        await self.db.refresh(call)
        await self.db.refresh(fresh)
        self.assertIsNone(call.next_retry_at, "overdue by more than an hour: dropped, not saved for a burst")
        self.assertEqual(fresh.next_retry_at, later - timedelta(minutes=10), "recently due: kept for when calling resumes")

    # ── The plan dials its own callbacks, after checking again ──

    async def test_a_booked_callback_is_rechecked_before_dialling(self):
        lead, _, _ = await self.texted()
        await self.reply("In 20 minutes")
        await self.db.commit()
        dial = AsyncMock(return_value="CA-test")
        due = NOW + timedelta(minutes=21)
        with patch("app.services.followup._calling_blocked", AsyncMock(return_value=None)), \
                patch("app.core.fraud.check_call_velocity", AsyncMock(return_value=True)), \
                patch("app.services.campaign_engine.place_call", dial):
            self.db.add(DoNotCall(tenant_id=self.tenant.id, phone=PHONE, reason="test"))
            await self.db.flush()
            self.assertEqual(await followup.place_due(self.db, due), 0, "an opt-out since booking wins")
            dial.assert_not_called()
            self.assertEqual((await self.plan(lead)).state, "stopped")

    async def test_a_booked_callback_is_dialled_once(self):
        lead, _, _ = await self.texted()
        await self.reply("In 20 minutes")
        await self.db.commit()
        dial = AsyncMock(return_value="CA-test")
        due = NOW + timedelta(minutes=21)
        with patch("app.services.followup._calling_blocked", AsyncMock(return_value=None)), \
                patch("app.core.fraud.check_call_velocity", AsyncMock(return_value=True)), \
                patch("app.services.campaign_engine.place_call", dial):
            self.assertEqual(await followup.place_due(self.db, due), 1)
            self.assertEqual(await followup.place_due(self.db, due), 0, "the claim stops a second dial")
        plan = await self.plan(lead)
        placed = await self.db.get(Call, plan.callback_call_id)
        self.assertEqual((plan.state, placed.dial_purpose), ("dialing", "callback"))


if __name__ == "__main__":
    unittest.main()
