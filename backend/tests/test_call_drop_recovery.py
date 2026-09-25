"""Call-drop recovery: detection, email sequencing, replies and callbacks.

The behaviour these cover is the part that can quietly go wrong in production —
emailing someone twice, emailing someone who opted out, calling at a time nobody
agreed to, or one tenant seeing another's conversation. Nothing here sends an
email, places a call or calls a model: the provider and the LLM are replaced.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import test_billing_campaign_safety as fixtures

from app.config import settings
from app.models.db_models import (Call, Campaign, CampaignLead, DoNotCall, EmailMessage,
                                  EmailReplyAnalysis, EmailSuppression, Lead, RecoveryWorkflow,
                                  Tenant, utcnow)
from app.services import email_outbox, inbound_email, recovery, recovery_runner, reply_classifier
from app.services.campaign_engine import handle_status
from app.services.email import EmailError, InboundEmail, SendResult, is_auto_response, strip_quoted_reply

UTC = timezone.utc


class ClassifyOutcomeTests(unittest.TestCase):
    """The line between "they hung up on us" and "nobody was there"."""

    def _call(self, **kw):
        base = dict(status="completed", transcript=[], started_at=datetime(2026, 9, 23, 10, 0, tzinfo=UTC),
                    ended_at=datetime(2026, 9, 23, 10, 0, 4, tzinfo=UTC), duration_seconds=4,
                    voicemail_left=False)
        base.update(kw)
        return Call(tenant_id="t", **base)

    def test_answered_then_silent_hangup_is_a_drop(self):
        self.assertEqual(recovery.classify_outcome(self._call(), 12),
                         recovery.OUTCOME_IMMEDIATE_DISCONNECT)

    def test_a_real_conversation_is_never_a_drop(self):
        call = self._call(transcript=[{"speaker": "prospect", "text": "Yes, tell me more."}])
        self.assertEqual(recovery.classify_outcome(call, 12), recovery.OUTCOME_CONVERSATION)

    def test_unanswered_call_is_not_a_drop_however_short(self):
        self.assertEqual(recovery.classify_outcome(self._call(status="no_answer"), 12),
                         recovery.OUTCOME_NO_ANSWER)

    def test_never_connected_is_not_a_drop(self):
        # No started_at means the provider never reported it answered.
        call = self._call(started_at=None, ended_at=datetime(2026, 9, 23, 10, 0, 4, tzinfo=UTC))
        self.assertEqual(recovery.classify_outcome(call, 12), recovery.OUTCOME_NO_ANSWER)

    def test_voicemail_is_not_a_drop(self):
        self.assertEqual(recovery.classify_outcome(self._call(voicemail_left=True), 12),
                         recovery.OUTCOME_VOICEMAIL)

    def test_long_silence_is_dead_air_not_a_drop(self):
        call = self._call(ended_at=datetime(2026, 9, 23, 10, 1, 0, tzinfo=UTC), duration_seconds=60)
        self.assertEqual(recovery.classify_outcome(call, 12), recovery.OUTCOME_NO_ANSWER)

    def test_threshold_is_the_boundary_and_is_configurable(self):
        call = self._call(ended_at=datetime(2026, 9, 23, 10, 0, 20, tzinfo=UTC), duration_seconds=20)
        self.assertEqual(recovery.classify_outcome(call, 12), recovery.OUTCOME_NO_ANSWER)
        self.assertEqual(recovery.classify_outcome(call, 30), recovery.OUTCOME_IMMEDIATE_DISCONNECT)

    def test_connected_time_is_measured_from_answer_not_from_dial(self):
        # 40s of ringing then a 3s hangup is still a 3s drop.
        call = self._call(started_at=datetime(2026, 9, 23, 10, 0, 40, tzinfo=UTC),
                          ended_at=datetime(2026, 9, 23, 10, 0, 43, tzinfo=UTC), duration_seconds=43)
        self.assertEqual(recovery.connected_seconds(call), 3)
        self.assertEqual(recovery.classify_outcome(call, 12), recovery.OUTCOME_IMMEDIATE_DISCONNECT)


class ReplyParsingTests(unittest.TestCase):
    def test_quoted_history_is_dropped(self):
        body = ("Sure, call me tomorrow at 3.\n\n"
                "On Tue, 22 Sep 2026 at 10:02, Rizzon <x@y.com> wrote:\n> Original email\n> more")
        self.assertEqual(strip_quoted_reply(body), "Sure, call me tomorrow at 3.")

    def test_out_of_office_is_detected_from_headers(self):
        self.assertTrue(is_auto_response({"Auto-Submitted": "auto-replied"}, "Re: hello", "back monday"))

    def test_out_of_office_is_detected_from_wording(self):
        self.assertTrue(is_auto_response({}, "Automatic reply: away", "I am currently out of the office."))

    def test_an_ordinary_reply_is_not_an_auto_response(self):
        self.assertFalse(is_auto_response({}, "Re: your call", "Sounds good, call me Friday."))

    def test_unsubscribe_wording_bypasses_the_model(self):
        result = reply_classifier._deterministic_override("Please remove me from your list.", "")
        self.assertIsNotNone(result)
        self.assertEqual(result.intent, "UNSUBSCRIBE")
        self.assertEqual(result.confidence, 1.0)

    def test_unknown_intent_becomes_unclear_with_no_confidence(self):
        coerced = reply_classifier._coerce({"intent": "VERY_KEEN", "confidence": 0.99})
        self.assertEqual(coerced.intent, "UNCLEAR")
        self.assertEqual(coerced.confidence, 0.0)

    def test_callback_flag_cannot_be_set_without_the_matching_intent(self):
        coerced = reply_classifier._coerce({"intent": "NEGATIVE", "callback_requested": True,
                                            "interested": True, "confidence": 0.9})
        self.assertFalse(coerced.callback_requested)
        self.assertFalse(coerced.interested)


class CallbackTimeTests(unittest.TestCase):
    """Resolving the prospect's own words, in the prospect's own timezone."""

    received = datetime(2026, 9, 23, 14, 0, tzinfo=UTC)  # Wednesday, 19:30 in India

    def resolve(self, text, tz="Asia/Kolkata"):
        return reply_classifier.resolve_callback(text, received_at=self.received, tz=tz)

    def test_tomorrow_at_three_is_local_afternoon(self):
        self.assertEqual(self.resolve("tomorrow at 3"), datetime(2026, 9, 24, 9, 30, tzinfo=UTC))

    def test_a_weekday_resolves_to_the_coming_one(self):
        self.assertEqual(self.resolve("Friday afternoon"), datetime(2026, 9, 25, 9, 30, tzinfo=UTC))

    def test_the_same_words_differ_by_timezone(self):
        india = self.resolve("tomorrow at 3")
        new_york = self.resolve("tomorrow at 3", tz="America/New_York")
        self.assertNotEqual(india, new_york)
        self.assertEqual(new_york, datetime(2026, 9, 24, 19, 0, tzinfo=UTC))  # 15:00 EDT

    def test_vague_text_resolves_to_nothing(self):
        self.assertIsNone(self.resolve("sometime soon"))
        self.assertIsNone(self.resolve(""))

    def test_a_time_already_past_today_is_refused(self):
        # 09:00 IST on the day the reply arrived at 19:30 IST is gone.
        self.assertIsNone(self.resolve("today at 9am"))

    def test_a_relative_time_counts_from_the_reply(self):
        self.assertEqual(self.resolve("in 30 minutes"), self.received + timedelta(minutes=30))
        self.assertEqual(self.resolve("after 2 hours"), self.received + timedelta(hours=2))
        self.assertEqual(self.resolve("in an hour"), self.received + timedelta(hours=1))
        self.assertEqual(self.resolve("in half an hour"), self.received + timedelta(minutes=30))

    def test_a_bare_duration_is_the_same_as_in(self):
        # "call me in 5 min" comes back from the model as just "5 minutes".
        self.assertEqual(self.resolve("5 minutes"), self.received + timedelta(minutes=5))
        self.assertEqual(self.resolve("10 mins"), self.received + timedelta(minutes=10))
        self.assertEqual(self.resolve("2 hours from now"), self.received + timedelta(hours=2))
        # A duration inside a longer phrase is how long to talk, not when.
        self.assertEqual(self.resolve("tomorrow at 3 for 30 minutes"), datetime(2026, 9, 24, 9, 30, tzinfo=UTC))

    def test_noon_today_is_twelve_not_midnight(self):
        morning = datetime(2026, 9, 25, 5, 57, tzinfo=UTC)  # 11:27 IST
        self.assertEqual(reply_classifier.resolve_callback("12:00 PM Today", received_at=morning, tz="Asia/Kolkata"),
                         datetime(2026, 9, 25, 6, 30, tzinfo=UTC))


class ClassificationPromptTests(unittest.TestCase):
    def test_the_prompt_asks_for_the_confidence_the_workflow_gates_on(self):
        # Without it in the JSON shape the model leaves it out, every reply scores
        # 0 and goes to a person instead of booking the callback it asked for.
        prompt = reply_classifier.gemini_service.load_prompt("reply_classification_prompt.txt")
        self.assertIn('"confidence"', prompt)


class RecoveryDatabaseTests(fixtures.DatabaseTests):
    """Detection, eligibility and the sequence, against a real database."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.campaign.status = "running"
        # Pretend the provider is configured; nothing is actually sent.
        self._settings = patch.multiple(settings, resend_api_key="test-key",
                                        resend_from_email="agent@khoj.test",
                                        recovery_disconnect_seconds=12)
        self._settings.start()
        await self.db.commit()

    async def asyncTearDown(self):
        self._settings.stop()
        await super().asyncTearDown()

    async def drop_lead(self, email="prospect@acme.test", **kw):
        lead = Lead(tenant_id=self.tenant.id, status="contacted", phone="+12025550123",
                    email=email, prospect_name="Sarah Thompson", company_name="ACME",
                    requirement_title="inventory automation", source_platform="a public board",
                    dedupe_key=uuid4().hex, **kw)
        self.db.add(lead)
        await self.db.flush()
        return lead

    async def dropped_call(self, lead, seconds=4, **kw):
        kw.setdefault("started_at", utcnow() - timedelta(seconds=seconds))
        call = Call(tenant_id=self.tenant.id, lead_id=lead.id, status="in_progress", channel="phone",
                    direction="outbound", campaign_id=self.campaign.id,
                    transcript=[{"speaker": "agent", "text": "Hello, I'm an AI assistant calling..."}], **kw)
        self.db.add(call)
        await self.db.flush()
        return call

    async def workflows(self):
        return (await self.db.execute(
            __import__("sqlalchemy").select(RecoveryWorkflow))).scalars().all()

    async def emails(self):
        return (await self.db.execute(
            __import__("sqlalchemy").select(EmailMessage).order_by(EmailMessage.created_at))).scalars().all()

    # ── detection ────────────────────────────────────────────────────────────

    async def test_a_drop_starts_recovery_and_does_not_burn_a_retry(self):
        lead = await self.drop_lead()
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id,
                          status="calling", attempts=1)
        self.db.add(cl)
        await self.db.flush()
        call = await self.dropped_call(lead, campaign_lead_id=cl.id)

        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()

        self.assertEqual(call.outcome_class, recovery.OUTCOME_IMMEDIATE_DISCONNECT)
        self.assertEqual(len(await self.workflows()), 1)
        # The enrolment stands down instead of redialling someone who hung up.
        self.assertEqual(cl.status, "completed")
        self.assertIsNone(cl.next_attempt_at)

    async def test_a_normal_completed_call_starts_nothing(self):
        lead = await self.drop_lead()
        call = await self.dropped_call(lead)
        call.transcript = [*call.transcript, {"speaker": "prospect", "text": "Tell me more."}]
        with patch("app.services.campaign_engine.analyze_call_background", new=AsyncMock()):
            await handle_status(self.db, call, "completed", 65, None)
        await self.db.commit()
        self.assertEqual(call.outcome_class, recovery.OUTCOME_CONVERSATION)
        self.assertEqual(await self.workflows(), [])

    async def test_a_no_answer_starts_nothing_and_still_retries(self):
        lead = await self.drop_lead()
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id,
                          status="calling", attempts=1)
        self.db.add(cl)
        await self.db.flush()
        call = await self.dropped_call(lead, campaign_lead_id=cl.id, started_at=None)
        await handle_status(self.db, call, "no-answer", 0, None)
        await self.db.commit()
        self.assertEqual(await self.workflows(), [])
        self.assertIsNotNone(cl.next_attempt_at)  # ordinary retry still scheduled

    async def test_a_lead_without_an_email_is_not_emailed_but_is_still_retried(self):
        lead = await self.drop_lead(email=None)
        cl = CampaignLead(tenant_id=self.tenant.id, campaign_id=self.campaign.id, lead_id=lead.id,
                          status="calling", attempts=1)
        self.db.add(cl)
        await self.db.flush()
        call = await self.dropped_call(lead, campaign_lead_id=cl.id)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        self.assertEqual(await self.workflows(), [])
        # Going silent would be worse than calling back, so the retry survives.
        self.assertIsNotNone(cl.next_attempt_at)

    async def test_a_suppressed_address_is_never_emailed(self):
        lead = await self.drop_lead()
        self.db.add(EmailSuppression(tenant_id=self.tenant.id, email=lead.email, reason="unsubscribe"))
        await self.db.flush()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        self.assertEqual(await self.workflows(), [])

    async def test_a_do_not_call_lead_is_never_emailed(self):
        lead = await self.drop_lead()
        self.db.add(DoNotCall(tenant_id=self.tenant.id, phone="12025550123"))
        await self.db.flush()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        self.assertEqual(await self.workflows(), [])

    async def test_a_duplicate_provider_webhook_does_not_start_a_second_workflow(self):
        lead = await self.drop_lead()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        # Twilio retrying the same status callback.
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        self.assertEqual(len(await self.workflows()), 1)

    async def test_recovery_can_be_turned_off_per_campaign(self):
        self.campaign.recovery_enabled = False
        lead = await self.drop_lead()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        self.assertEqual(await self.workflows(), [])

    # ── the email sequence ───────────────────────────────────────────────────

    async def start_sequence(self, lead=None):
        """Drop a call, run the runner, and send whatever it queued."""
        lead = lead or await self.drop_lead()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        workflow = (await self.workflows())[0]
        workflow.next_followup_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        with patch("app.services.recovery_email.gemini_service.generate_object",
                   new=AsyncMock(side_effect=Exception("offline"))):
            await recovery_runner.tick()
        return lead, workflow

    async def send_queued(self):
        """Run the outbox with the provider replaced."""
        with patch("app.services.email_outbox.get_provider") as provider:
            provider.return_value.configured.return_value = True
            provider.return_value.send = AsyncMock(
                return_value=SendResult(provider_message_id=f"prov_{uuid4().hex[:8]}"))
            await email_outbox.tick()

    async def test_the_first_email_is_queued_once_and_only_once(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        messages = [m for m in await self.emails() if m.message_type == "recovery_initial"]
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].delivery_status, "sent")
        self.assertEqual(messages[0].to_email, lead.email)
        # Running the runner again must not produce a second first-email.
        await recovery_runner.tick()
        await self.db.commit()
        self.assertEqual(len([m for m in await self.emails() if m.message_type == "recovery_initial"]), 1)

    async def test_the_fallback_email_never_invents_a_claim(self):
        lead, _ = await self.start_sequence()
        body = (await self.emails())[0].body_text.lower()
        for forbidden in ("discount", "guarantee", "%", "$", "certified"):
            self.assertNotIn(forbidden, body)
        self.assertIn("automated assistant", body)
        self.assertIn("reply", body)

    async def test_a_draft_making_an_unsupported_claim_is_rejected(self):
        from app.services.recovery_email import _sanitise
        self.assertIsNone(_sanitise("Save 40% today", "x" * 200, "ACME"))
        self.assertIsNone(_sanitise("Hello", "We guarantee results. " + "x" * 100, "ACME"))
        self.assertIsNotNone(_sanitise("About your requirement", "A plain honest note. " * 6, "ACME"))

    async def test_followups_stop_at_the_configured_maximum(self):
        self.campaign.recovery_max_followups = 2
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()

        for _ in range(4):
            await self.db.refresh(workflow)
            if workflow.status in recovery.TERMINAL_STATUSES:
                break
            workflow.next_followup_at = utcnow() - timedelta(seconds=1)
            await self.db.commit()
            await recovery_runner.tick()
            await self.send_queued()
            await self.db.commit()

        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        followups = [m for m in await self.emails() if m.message_type == "recovery_followup"]
        self.assertEqual(len(followups), 2)
        self.assertEqual(workflow.status, "no_response")
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_NO_RESPONSE)
        self.assertEqual(lead.status, "handed_off")
        self.assertEqual(lead.attention_reason, recovery.HANDOVER_NO_RESPONSE)

    async def test_a_paused_campaign_does_not_send_followups(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        self.campaign.status = "paused"
        workflow.next_followup_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        await recovery_runner.tick()
        await self.db.commit()
        self.assertEqual([m for m in await self.emails() if m.message_type == "recovery_followup"], [])

    # ── replies ──────────────────────────────────────────────────────────────

    async def deliver_reply(self, lead, workflow, text, intent, *, confidence=0.95,
                            callback_text="", headers=None, questions=None):
        """Feed an inbound reply through the webhook path with the model stubbed."""
        original = (await self.emails())[0]
        inbound = InboundEmail(
            from_email=lead.email, to_email=original.from_email, subject=f"Re: {original.subject}",
            body_text=text, message_id=f"<{uuid4().hex}@acme.test>", in_reply_to=original.message_id,
            references=[original.message_id], provider_message_id=f"prov_{uuid4().hex[:8]}",
            received_at=utcnow(), headers=headers or {})
        stub = reply_classifier.Classification(
            intent=intent, sentiment="positive", confidence=confidence, interested=intent in
            reply_classifier.POSITIVE_INTENTS, callback_requested=intent == "CALLBACK_TIME_PROVIDED",
            callback_text=callback_text, timezone="", requires_human=False, is_auto_reply=False,
            return_date="", questions=list(questions or []), summary="stubbed", raw={})
        with patch("app.services.inbound_email.reply_classifier.classify",
                   new=AsyncMock(return_value=stub)):
            outcome = await inbound_email.handle_inbound(self.db, inbound)
        await self.db.commit()
        return inbound, outcome

    async def test_a_reply_cancels_the_pending_followup(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        self.assertIsNotNone(workflow.next_followup_at)

        await self.deliver_reply(lead, workflow, "Call me tomorrow at 3", "CALLBACK_TIME_PROVIDED",
                                 callback_text="tomorrow at 3")
        await self.db.refresh(workflow)
        self.assertIsNone(workflow.next_followup_at)
        self.assertEqual(workflow.status, "callback_scheduled")

        # Even if the scheduler runs, no follow-up may go out.
        await recovery_runner.tick()
        await self.db.commit()
        self.assertEqual([m for m in await self.emails() if m.message_type == "recovery_followup"], [])

    async def test_a_callback_time_is_scheduled_and_the_lead_moves_to_callback(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "Call me tomorrow at 3", "CALLBACK_TIME_PROVIDED",
                                 callback_text="tomorrow at 3")
        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        self.assertIsNotNone(workflow.callback_at)
        self.assertGreater(workflow.callback_at, utcnow())
        self.assertEqual(lead.status, "callback")

    async def test_an_unsubscribe_stops_everything_and_suppresses_the_address(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "Remove me from your list", "UNSUBSCRIBE", confidence=1.0)
        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        self.assertEqual(workflow.status, "opted_out")
        self.assertIsNone(workflow.next_followup_at)
        self.assertEqual(lead.status, "do_not_call")
        self.assertTrue(await recovery.is_suppressed(self.db, self.tenant.id, lead.email))

    async def test_a_negative_reply_ends_the_sequence_and_hands_over(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "Not interested, thanks", "NEGATIVE")
        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        self.assertIn(workflow.status, recovery.TERMINAL_STATUSES)
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_NEGATIVE)
        self.assertEqual(lead.status, "not_interested")

    async def test_a_low_confidence_reply_goes_to_a_human_not_to_a_guess(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "Maybe. Who is this?", "POSITIVE", confidence=0.2)
        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        self.assertEqual(workflow.status, "needs_human")
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_LOW_CONFIDENCE)
        self.assertEqual(lead.status, "handed_off")
        self.assertIsNone(workflow.callback_at)

    async def test_an_out_of_office_is_not_treated_as_interest(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "I am out of the office until Monday.",
                                 "OUT_OF_OFFICE", headers={"Auto-Submitted": "auto-replied"})
        await self.db.refresh(workflow)
        self.assertIsNone(workflow.callback_at)
        self.assertEqual(workflow.reply_intent, "OUT_OF_OFFICE")
        self.assertNotIn(workflow.status, ("callback_scheduled",))

    async def test_a_positive_reply_without_a_time_asks_for_one(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "Yes, interested.", "POSITIVE")
        await self.db.refresh(workflow)
        replies = [m for m in await self.emails() if m.message_type == "recovery_reply"]
        self.assertEqual(len(replies), 1)
        self.assertIn("what time", replies[0].body_text.lower())
        self.assertIsNone(workflow.callback_at)

    async def test_a_duplicate_inbound_webhook_is_processed_once(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        inbound, first = await self.deliver_reply(lead, workflow, "Call me tomorrow at 3",
                                                  "CALLBACK_TIME_PROVIDED", callback_text="tomorrow at 3")
        with patch("app.services.inbound_email.reply_classifier.classify", new=AsyncMock()) as again:
            second = await inbound_email.handle_inbound(self.db, inbound)
            await self.db.commit()
            again.assert_not_awaited()
        self.assertTrue(second.startswith("duplicate"))
        analyses = (await self.db.execute(
            __import__("sqlalchemy").select(EmailReplyAnalysis))).scalars().all()
        self.assertEqual(len(analyses), 1)

    async def test_replies_stay_in_the_same_thread(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.deliver_reply(lead, workflow, "Yes, interested.", "POSITIVE")
        messages = await self.emails()
        roots = {m.thread_root_id for m in messages}
        self.assertEqual(len(roots), 1, "every message must share one thread root")
        outbound_reply = [m for m in messages if m.message_type == "recovery_reply"][0]
        self.assertIsNotNone(outbound_reply.in_reply_to)

    # ── isolation ────────────────────────────────────────────────────────────

    async def test_one_tenant_cannot_match_another_tenants_conversation(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()

        other = Tenant(name="Other workspace")
        self.db.add(other)
        await self.db.flush()
        stranger = InboundEmail(
            from_email="someone-else@nowhere.test", to_email="agent@khoj.test", subject="Hello",
            body_text="Who are you?", message_id=f"<{uuid4().hex}@nowhere.test>",
            provider_message_id="prov_x", received_at=utcnow())
        outcome = await inbound_email.handle_inbound(self.db, stranger)
        await self.db.commit()
        self.assertEqual(outcome, "unmatched")
        self.assertEqual(len((await self.db.execute(
            __import__("sqlalchemy").select(EmailReplyAnalysis))).scalars().all()), 0)


if __name__ == "__main__":
    unittest.main()


class RecoveryApiTests(RecoveryDatabaseTests):
    """The endpoints the workspace actually calls, including who may call them."""

    async def test_lead_recovery_returns_the_workflow_and_the_thread(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        result = await self.client.get(f"/recovery/leads/{lead.id}")
        self.assertEqual(result.status_code, 200)
        payload = result.json()
        self.assertEqual(payload["workflow"]["id"], workflow.id)
        self.assertEqual(payload["workflow"]["disconnectSeconds"], 4)
        self.assertEqual(len(payload["messages"]), 1)
        self.assertEqual(payload["messages"][0]["direction"], "outbound")
        self.assertFalse(payload["emailSuppressed"])

    async def test_a_lead_with_no_recovery_returns_an_empty_shape_not_an_error(self):
        lead = await self.drop_lead(email="quiet@acme.test")
        await self.db.commit()
        payload = (await self.client.get(f"/recovery/leads/{lead.id}")).json()
        self.assertIsNone(payload["workflow"])
        self.assertEqual(payload["messages"], [])

    async def test_pause_and_resume_are_audited(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        paused = await self.client.post(f"/recovery/workflows/{workflow.id}/pause", json={"paused": True})
        self.assertEqual(paused.status_code, 200)
        self.assertTrue(paused.json()["paused"])
        resumed = await self.client.post(f"/recovery/workflows/{workflow.id}/pause", json={"paused": False})
        self.assertFalse(resumed.json()["paused"])
        actions = [a.action for a in (await self.db.execute(
            __import__("sqlalchemy").select(fixtures.AuditLog))).scalars().all()]
        self.assertIn("recovery.paused", actions)
        self.assertIn("recovery.resumed", actions)

    async def test_resuming_before_the_first_email_sends_it_on_the_next_tick(self):
        lead = await self.drop_lead()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        workflow = (await self.workflows())[0]
        await self.client.post(f"/recovery/workflows/{workflow.id}/pause", json={"paused": True})
        # The first email falls due while the sequence is paused: nothing is written.
        workflow.next_followup_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        await recovery_runner.tick()
        self.assertEqual(await self.emails(), [])

        await self.client.post(f"/recovery/workflows/{workflow.id}/pause", json={"paused": False})
        with patch("app.services.recovery_email.gemini_service.generate_object",
                   new=AsyncMock(side_effect=Exception("offline"))):
            await recovery_runner.tick()
        await self.send_queued()
        await self.db.commit()
        initial = [m for m in await self.emails() if m.message_type == "recovery_initial"]
        self.assertEqual(len(initial), 1)
        self.assertEqual(initial[0].delivery_status, "sent")

    async def test_send_now_before_the_first_email_sends_the_first_email(self):
        lead = await self.drop_lead()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        workflow = (await self.workflows())[0]
        with patch("app.services.recovery_email.gemini_service.generate_object",
                   new=AsyncMock(side_effect=Exception("offline"))):
            first = await self.client.post(f"/recovery/workflows/{workflow.id}/send-followup")
            self.assertEqual(first.status_code, 200)
            again = await self.client.post(f"/recovery/workflows/{workflow.id}/send-followup")
            self.assertEqual(again.status_code, 400)
        types = [m.message_type for m in await self.emails()]
        self.assertEqual(types, ["recovery_initial"])

    async def test_send_now_retries_a_first_email_the_provider_refused(self):
        lead = await self.drop_lead()
        call = await self.dropped_call(lead)
        await handle_status(self.db, call, "completed", 4, None)
        await self.db.commit()
        workflow = (await self.workflows())[0]
        with patch("app.services.recovery_email.gemini_service.generate_object",
                   new=AsyncMock(side_effect=Exception("offline"))):
            await self.client.post(f"/recovery/workflows/{workflow.id}/send-followup")
        with patch("app.services.email_outbox.get_provider") as provider:
            provider.return_value.configured.return_value = True
            provider.return_value.send = AsyncMock(side_effect=EmailError("refused"))
            await email_outbox.tick()
        message = (await self.emails())[0]
        await self.db.refresh(message)
        self.assertEqual((message.delivery_status, message.attempts), ("queued", 1))
        self.assertGreater(message.next_attempt_at, utcnow())

        retried = await self.client.post(f"/recovery/workflows/{workflow.id}/send-followup")
        self.assertEqual(retried.status_code, 200)
        await self.send_queued()
        await self.db.refresh(message)
        self.assertEqual(message.delivery_status, "sent")
        self.assertEqual(len(await self.emails()), 1)

    async def test_cancelling_hands_the_lead_back(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        result = await self.client.post(f"/recovery/workflows/{workflow.id}/cancel")
        self.assertEqual(result.status_code, 200)
        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        self.assertEqual(workflow.status, "cancelled")
        self.assertIsNone(workflow.next_followup_at)
        self.assertEqual(lead.status, "handed_off")

    async def test_do_not_email_stops_the_sequence_and_blocks_the_outbox(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        result = await self.client.post(f"/recovery/leads/{lead.id}/do-not-email", json={"reason": "manual"})
        self.assertEqual(result.status_code, 200)
        await self.db.refresh(workflow)
        self.assertEqual(workflow.status, "opted_out")
        # A message queued before the suppression must still not go out.
        queued = EmailMessage(tenant_id=self.tenant.id, lead_id=lead.id, workflow_id=workflow.id,
                              direction="outbound", message_type="recovery_followup", to_email=lead.email,
                              from_email="agent@khoj.test", subject="x", body_text="y",
                              delivery_status="queued", next_attempt_at=utcnow(),
                              idempotency_key=f"{workflow.id}:manual-test:0")
        self.db.add(queued)
        await self.db.commit()
        await self.send_queued()
        await self.db.refresh(queued)
        self.assertEqual(queued.delivery_status, "failed")
        self.assertIn("do-not-email", queued.last_error)

    async def test_a_callback_cannot_be_booked_in_the_past(self):
        lead, workflow = await self.start_sequence()
        await self.db.commit()
        past = await self.client.post(f"/recovery/workflows/{workflow.id}/callback",
                                      json={"at": "2020-01-01 10:00", "timezone": "UTC"})
        self.assertEqual(past.status_code, 400)
        bad = await self.client.post(f"/recovery/workflows/{workflow.id}/callback",
                                     json={"at": "not a date", "timezone": "UTC"})
        self.assertEqual(bad.status_code, 400)

    async def test_another_tenants_workflow_is_not_reachable(self):
        lead, workflow = await self.start_sequence()
        await self.db.commit()

        other = Tenant(name="Rival workspace")
        self.db.add(other)
        await self.db.flush()
        intruder = fixtures.User(tenant_id=other.id, name="Rival", email="rival@example.invalid",
                                 password_hash="unused", role="owner")
        self.db.add(intruder)
        await self.db.commit()
        tokens = await fixtures.start_session(self.db, intruder)
        await self.db.commit()

        import httpx
        from app.main import app
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1",
                                     headers={"Authorization": f"Bearer {tokens['token']}"}) as rival:
            self.assertEqual((await rival.get(f"/recovery/leads/{lead.id}")).status_code, 404)
            self.assertEqual((await rival.post(f"/recovery/workflows/{workflow.id}/cancel")).status_code, 404)
            self.assertEqual((await rival.post(f"/recovery/workflows/{workflow.id}/pause",
                                               json={"paused": True})).status_code, 404)
            stats = (await rival.get("/recovery/stats")).json()
            self.assertEqual(stats["immediateDrops"], 0)

    async def test_stats_count_every_outcome_including_the_bad_ones(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        stats = (await self.client.get("/recovery/stats")).json()
        self.assertEqual(stats["immediateDrops"], 1)
        self.assertEqual(stats["emailsSent"], 1)
        self.assertEqual(stats["recoveredLeads"], 0)
        self.assertEqual(stats["recoveryRate"], 0.0)

        await self.deliver_reply(lead, workflow, "Call me tomorrow at 3", "CALLBACK_TIME_PROVIDED",
                                 callback_text="tomorrow at 3")
        after = (await self.client.get("/recovery/stats")).json()
        self.assertEqual(after["recoveredLeads"], 1)
        self.assertEqual(after["callbacksScheduled"], 1)
        self.assertEqual(after["recoveryRate"], 100.0)
