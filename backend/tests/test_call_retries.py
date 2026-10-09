"""Retrying an unanswered call, and the voicemail left when nobody picks up.

Campaign calls are retried through their CampaignLead. A call placed with "Call
now" has no enrolment, so the attempt count lives on the call itself — these tests
cover that path, the calling-window clamp, and the guards that stop a retry from
dialling someone who has since responded or opted out.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
No call is placed and no AI request is made: both are replaced.
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from zoneinfo import ZoneInfo

import test_billing_campaign_safety as fixtures
from sqlalchemy import select

from app.config import settings
from app.models.db_models import Call, DoNotCall, Lead, Notification, utcnow
from app.services.call_analysis import _update_enrolment, planned_retry_at, schedule_call_retry
from app.services.campaign_engine import _place_due_retries, handle_status
from app.services.timezones import next_time_within_window


class CallingWindowTests(unittest.TestCase):
    """A retry must never land in the middle of the prospect's night."""

    def test_a_night_time_retry_moves_to_the_next_morning(self):
        night = datetime(2026, 9, 21, 22, 0, tzinfo=timezone.utc)  # 03:30 next day in IST
        moved = next_time_within_window(night, "Asia/Kolkata")
        local = moved.astimezone(ZoneInfo("Asia/Kolkata"))
        self.assertEqual((local.hour, local.minute), (9, 0))
        self.assertGreater(moved, night, "the wait may only be lengthened, never shortened")

    def test_a_time_already_inside_the_window_is_left_alone(self):
        fine = datetime(2026, 9, 21, 6, 0, tzinfo=timezone.utc)  # 11:30 IST, a Monday
        self.assertEqual(next_time_within_window(fine, "Asia/Kolkata"), fine)

    def test_a_weekend_retry_waits_for_monday(self):
        saturday = datetime(2026, 9, 25, 20, 0, tzinfo=timezone.utc)  # Sat 01:30 IST
        local = next_time_within_window(saturday, "Asia/Kolkata").astimezone(ZoneInfo("Asia/Kolkata"))
        self.assertEqual(local.weekday(), 0, "Saturday and Sunday are not calling days")
        self.assertEqual((local.hour, local.minute), (9, 0))


class StandaloneRetryTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def a_call(self, **kw) -> Call:
        lead = kw.pop("lead", None) or await self.lead()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="outbound",
                    status="queued", to_number=lead.phone, **kw)
        self.db.add(call)
        await self.db.flush()
        return call

    async def test_an_unanswered_call_schedules_the_next_attempt(self):
        call = await self.a_call()
        await handle_status(self.db, call, "no-answer", 0, None)
        self.assertEqual(call.status, "no_answer")
        self.assertIsNotNone(call.next_retry_at, "an unanswered call must be retried")
        self.assertGreater(call.next_retry_at, utcnow())
        self.assertEqual(call.summary, "No answer.")

    async def test_the_retry_waits_the_configured_interval(self):
        lead = await self.lead()
        lead.timezone = "UTC"
        call = await self.a_call(lead=lead)
        before = utcnow()
        schedule_call_retry(call, lead)
        gap = (call.next_retry_at - before).total_seconds() / 60
        self.assertGreaterEqual(gap, settings.call_retry_minutes - 1,
                                "the wait may be pushed later by the window, never brought forward")

    async def test_attempts_stop_at_the_limit(self):
        call = await self.a_call(attempt_number=settings.call_max_attempts)
        schedule_call_retry(call, None)
        self.assertIsNone(call.next_retry_at, "the last attempt must not schedule another")

    async def test_a_cancelled_retry_is_never_rescheduled(self):
        call = await self.a_call(retry_cancelled=True)
        schedule_call_retry(call, None)
        self.assertIsNone(call.next_retry_at)
        await handle_status(self.db, call, "busy", 0, None)
        self.assertIsNone(call.next_retry_at, "cancelling must survive a later status webhook")

    async def test_a_completed_conversation_is_not_retried(self):
        call = await self.a_call()
        call.transcript = [{"speaker": "prospect", "text": "Yes, tell me more."}]
        # Patch the analysis itself, not _spawn: patching the spawner alone leaves the
        # coroutine created and never awaited.
        with patch("app.services.campaign_engine.analyze_call_background", new=AsyncMock()):
            await handle_status(self.db, call, "completed", 42, None)
        self.assertIsNone(call.next_retry_at, "someone who talked to us must not be called again by the retry")

    async def test_a_campaign_retry_is_announced_inside_the_campaign_window(self):
        """The voicemail must not promise a time the engine will not dial at."""
        from app.models.db_models import Campaign, CampaignLead

        lead = await self.lead()
        lead.timezone = "Asia/Kolkata"
        campaign = Campaign(tenant_id=self.tenant.id, name="Night owl", max_attempts=3,
                            retry_interval_minutes=120, window_start="09:00", window_end="18:00",
                            respect_lead_timezone=True)
        self.db.add(campaign)
        await self.db.flush()
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=campaign.id, lead_id=lead.id, attempts=1)
        self.db.add(cl)
        await self.db.flush()
        call = await self.a_call(lead=lead, campaign_id=campaign.id, campaign_lead_id=cl.id)

        planned = await planned_retry_at(self.db, call)
        local = planned.astimezone(ZoneInfo("Asia/Kolkata"))
        self.assertGreaterEqual(local.hour, 9)
        self.assertLessEqual(local.hour, 18)
        self.assertLess(local.weekday(), 5)

    async def test_a_phone_several_leads_share_is_rung_one_call_at_a_time(self):
        """A demo list rings the one verified phone for every lead.

        With three calls allowed at once, the second and third would reach a line
        already on the first call, come back busy and spend attempts for nothing.
        """
        from app.models.db_models import BusinessProfile, Campaign, CampaignLead
        from app.services.campaign_engine import _process_campaign

        self.db.add(BusinessProfile(tenant_id=self.tenant.id, analyzed_at=utcnow(), validation_status="approved"))
        campaign = Campaign(tenant_id=self.tenant.id, name="Demo", status="running", max_attempts=3)
        self.db.add(campaign)
        shared, other, busy = await self.lead(), await self.lead(), await self.lead()
        twin = await self.lead()
        other.phone, busy.phone = "+919876500001", "+919876500002"
        self.db.add(Call(tenant_id=self.tenant.id, status="in_progress", channel="phone", to_number=busy.phone))
        await self.db.flush()
        for lead in (shared, twin, other, busy):
            self.db.add(CampaignLead(tenant_id=self.tenant.id, campaign_id=campaign.id, lead_id=lead.id))
        await self.db.flush()

        dialer = AsyncMock()
        with patch("app.services.campaign_engine.create_and_dial", new=dialer), \
             patch("app.services.campaign_engine.telephony_status", return_value={"ready": True, "reason": ""}), \
             patch("app.services.campaign_engine.within_window", return_value=True), \
             patch("app.services.followup.in_calling_hours", return_value=True), \
             patch("app.services.campaign_engine.check_call_velocity", new=AsyncMock(return_value=True)), \
             patch.object(settings, "max_concurrent_calls_per_tenant", 10):
            await _process_campaign(self.db, campaign, utcnow())
        dialled = [c.args[2].phone for c in dialer.await_args_list]
        self.assertEqual(sorted(dialled), sorted([shared.phone, other.phone]),
                         "one call to the shared phone, none to a line already on a call")

    async def test_a_callback_without_an_enrolment_is_written_onto_the_call(self):
        """A "Call now" has no enrolment, so the callback has to live on the call itself."""
        lead = await self.lead()
        when = utcnow() + timedelta(days=1)
        call = await self.a_call(lead=lead, agent_outcome="callback", callback_requested_at=when)
        call.status = "completed"
        call.transcript = [{"speaker": "prospect", "text": "Call me tomorrow."}]
        await _update_enrolment(self.db, call, lead, True)
        self.assertEqual(call.next_retry_at, when, "the promised time is when the call must go out")
        self.assertEqual(lead.status, "callback")

    async def test_a_cancelled_call_does_not_resurrect_through_a_callback(self):
        lead = await self.lead()
        call = await self.a_call(lead=lead, agent_outcome="callback",
                                 callback_requested_at=utcnow() + timedelta(days=1), retry_cancelled=True)
        call.status = "completed"
        call.transcript = [{"speaker": "prospect", "text": "Call me tomorrow."}]
        await _update_enrolment(self.db, call, lead, True)
        self.assertIsNone(call.next_retry_at, "cancelling the retry cancels the callback with it")

    async def test_a_browser_test_call_never_books_a_real_callback(self):
        """A test call is practice: whoever played the prospect is not the lead. Seen on
        9 Oct 2026: "call me back tomorrow" on a test call became a retry the dialler owed."""
        lead = await self.lead()
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="web", direction="outbound",
                    status="completed", agent_outcome="callback", callback_requested_at=utcnow() + timedelta(days=1),
                    transcript=[{"speaker": "prospect", "text": "Call me back tomorrow at 11."}])
        self.db.add(call)
        await self.db.flush()
        await _update_enrolment(self.db, call, lead, True)
        self.assertIsNone(call.next_retry_at, "nothing is dialled from a practice call")
        self.assertIsNotNone(call.callback_requested_at, "what was said is still on the call")
        notes = (await self.db.execute(select(Notification).where(Notification.type == "call.callback"))).scalars().all()
        self.assertEqual(notes, [], "no 'the AI will call back' promise for a call that will not happen")

    async def test_planned_retry_time_is_known_before_the_call_ends(self):
        """The voicemail names the next attempt, so the time must exist while still on the call."""
        call = await self.a_call()
        self.assertIsNotNone(await planned_retry_at(self.db, call))
        call.attempt_number = settings.call_max_attempts
        self.assertIsNone(await planned_retry_at(self.db, call),
                          "no retry left means the voicemail must not promise one")


class RetryGuardTests(unittest.IsolatedAsyncioTestCase):
    """A retry is still an outbound call to a real person."""

    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def due_call(self, lead: Lead) -> Call:
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, channel="phone", direction="outbound",
                    status="no_answer", to_number=lead.phone,
                    next_retry_at=utcnow() - timedelta(minutes=1))
        self.db.add(call)
        await self.db.flush()
        return call

    async def run_tick(self, calling_hours: bool = True) -> AsyncMock:
        dialer = AsyncMock(return_value=Call(tenant_id=self.tenant.id, attempt_number=2))
        # These tests are about the other guards; calling hours are pinned so the
        # result does not depend on the time of day the suite runs.
        with patch("app.services.campaign_engine.create_and_dial", new=dialer), \
             patch("app.services.campaign_engine.telephony_status", return_value={"ready": True, "reason": ""}), \
             patch("app.services.followup.in_calling_hours", return_value=calling_hours):
            await _place_due_retries(self.db, utcnow())
        return dialer

    async def test_a_due_retry_is_dialled(self):
        call = await self.due_call(await self.lead())
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 1)
        self.assertIsNone(call.next_retry_at, "the marker is cleared so it cannot fire twice")

    async def test_a_retry_due_outside_calling_hours_waits_rather_than_dropping(self):
        call = await self.due_call(await self.lead())
        dialer = await self.run_tick(calling_hours=False)
        self.assertEqual(dialer.await_count, 0)
        self.assertIsNotNone(call.next_retry_at, "moved to the next calling window, not lost")

    async def test_a_prospect_who_already_responded_is_not_called_again(self):
        lead = await self.lead()
        lead.status = "interested"
        call = await self.due_call(lead)
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 0, "the AI stops once a prospect responds")
        self.assertIsNone(call.next_retry_at)

    async def test_a_do_not_call_number_is_not_retried(self):
        lead = await self.lead()
        self.db.add(DoNotCall(tenant_id=self.tenant.id, phone=lead.phone, reason="asked not to be called"))
        await self.due_call(lead)
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 0)

    async def spoke_and_asked_for_a_callback(self, lead: Lead) -> Call:
        call = await self.due_call(lead)
        call.status, call.agent_outcome = "completed", "callback"
        call.callback_requested_at = call.next_retry_at
        call.transcript = [{"speaker": "prospect", "text": "Can you call me back on Tuesday?"}]
        await self.db.flush()
        return call

    async def test_a_callback_the_prospect_asked_for_is_actually_placed(self):
        """The agent promises a time on the call; something has to honour it."""
        lead = await self.lead()
        lead.status = "callback"
        await self.spoke_and_asked_for_a_callback(lead)
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 1, "a callback promised to a person must be dialled")

    async def test_a_callback_left_on_a_browser_test_call_is_not_dialled(self):
        """Test calls analysed before that rule can still hold a due marker."""
        lead = await self.lead()
        lead.status = "callback"
        call = await self.spoke_and_asked_for_a_callback(lead)
        call.channel = "web"
        await self.db.flush()
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 0, "a practice call never rings the lead's phone")

    async def test_an_expired_test_call_callback_is_not_reported_as_missed(self):
        from app.services import followup

        practice = await self.spoke_and_asked_for_a_callback(await self.lead())
        practice.channel = "web"
        real = await self.spoke_and_asked_for_a_callback(await self.lead())
        for call in (practice, real):
            call.next_retry_at = call.callback_requested_at = utcnow() - timedelta(hours=3)
        await self.db.flush()
        self.assertEqual(await followup.expire_stale(self.db, utcnow()), 2)
        self.assertIsNone(practice.next_retry_at, "the stale marker is still cleared")
        missed = (await self.db.execute(select(Notification.link).where(
            Notification.type == "followup.callback_missed"))).scalars().all()
        self.assertEqual(missed, [f"/leads/{real.lead_id}"], "only the phone call's callback was missed")

    async def test_a_callback_nobody_actually_asked_for_is_not_placed(self):
        """Status alone is not evidence: the prospect must have spoken and asked."""
        lead = await self.lead()
        lead.status = "callback"
        await self.due_call(lead)
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 0, "an unsubstantiated callback must never be dialled")

    async def test_declining_still_outranks_a_callback_marker(self):
        lead = await self.lead()
        lead.status = "not_interested"
        await self.spoke_and_asked_for_a_callback(lead)
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 0, "someone who said no is never called again")

    async def test_a_retry_that_is_not_due_yet_is_left_alone(self):
        lead = await self.lead()
        call = await self.due_call(lead)
        call.next_retry_at = utcnow() + timedelta(hours=1)
        dialer = await self.run_tick()
        self.assertEqual(dialer.await_count, 0)
        self.assertIsNotNone(call.next_retry_at, "a future retry must stay scheduled")


if __name__ == "__main__":
    unittest.main()
