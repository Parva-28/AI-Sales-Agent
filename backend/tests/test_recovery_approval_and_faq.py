"""The human approval queue, and answering a question from approved knowledge only.

Two things here can cause real harm, so most of these tests are about refusing
rather than doing: an unapproved draft must not reach a prospect by any path,
and the AI must not answer a question the workspace never gave it an answer to.
The FAQ tests deliberately feed the validator well-formed, confident output that
is nevertheless ungrounded or unsupportable, because that is what a model
actually produces when it goes wrong — not obvious gibberish.

Nothing here sends an email or calls a model; the provider and the LLM are
replaced, exactly as in test_call_drop_recovery.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import test_billing_campaign_safety as fixtures
import test_call_drop_recovery as base
from sqlalchemy import select

from app.config import settings
from app.models.db_models import AuditLog, BusinessProfile, EmailMessage, Tenant
from app.services import email_outbox, faq_answer, recovery
from app.services.email import SendResult


# ── The claim filters, with no database in the way ───────────────────────────

class SensitiveTopicTests(unittest.TestCase):
    """Questions an unattended system must never answer, whatever is stored."""

    def test_pricing_questions_are_sensitive(self):
        for question in ("What does it cost?", "Can you send me a quote?",
                         "What are your rates?", "Is there a discount for a year?"):
            self.assertTrue(faq_answer.sensitive_topic(question), question)

    def test_legal_security_and_data_questions_are_sensitive(self):
        for question in ("Can I see your standard contract?", "Are you ISO certified?",
                         "Where is our data stored?", "Do you have an SLA?",
                         "How do you encrypt it?", "Is this GDPR compliant?"):
            self.assertTrue(faq_answer.sensitive_topic(question), question)

    def test_commitment_questions_are_sensitive(self):
        for question in ("How long would it take?", "Can you guarantee delivery?",
                         "Which other clients have you done this for?"):
            self.assertTrue(faq_answer.sensitive_topic(question), question)

    def test_an_ordinary_question_about_the_service_is_not_sensitive(self):
        for question in ("What exactly does your platform do?",
                         "Do you work with manufacturing companies?",
                         "Who would we be speaking to?"):
            self.assertEqual(faq_answer.sensitive_topic(question), "", question)


class AnswerValidationTests(unittest.TestCase):
    """`_validate` is the gate between model output and a prospect's inbox."""

    allowed = {"faq:0", "description", "service:1"}

    def good(self, **kw):
        base_answer = {
            "answerable": True, "sensitive": False, "unsupported": [], "confidence": 0.93,
            "answer": "We help operations teams plan inventory across several warehouses. "
                      "It is the same work described on our site, nothing bespoke.",
            "sources": ["faq:0"],
        }
        base_answer.update(kw)
        return base_answer

    def test_a_grounded_confident_answer_is_accepted(self):
        result = faq_answer._validate(self.good(), self.allowed)
        self.assertIsNotNone(result)
        self.assertEqual(result.sources, ["faq:0"])

    def test_an_answer_citing_knowledge_it_was_never_given_is_refused(self):
        # The shape of a hallucination: confident, fluent, sourced to nothing real.
        self.assertIsNone(faq_answer._validate(self.good(sources=["faq:47"]), self.allowed))

    def test_an_answer_with_no_source_at_all_is_refused(self):
        self.assertIsNone(faq_answer._validate(self.good(sources=[]), self.allowed))

    def test_low_confidence_is_refused_however_good_it_looks(self):
        self.assertIsNone(faq_answer._validate(self.good(confidence=0.5), self.allowed))

    def test_the_model_admitting_a_gap_is_refused(self):
        self.assertIsNone(faq_answer._validate(
            self.good(unsupported=["their question about onboarding time"]), self.allowed))

    def test_the_model_flagging_it_as_sensitive_is_refused(self):
        self.assertIsNone(faq_answer._validate(self.good(sensitive=True), self.allowed))

    def test_invented_pricing_and_promises_are_refused(self):
        # Each of these is the existing recovery-email filter doing its job.
        for text in ("We can cut your costs by 40% within a quarter, easily.",
                     "Plans start at $499 a month for the standard tier here.",
                     "We guarantee the rollout and offer a full money-back promise.",
                     "We are ISO certified and fully HIPAA compliant for this work.",
                     "We are the number one provider in this space by some margin."):
            self.assertIsNone(faq_answer._validate(self.good(answer=text), self.allowed), text)

    def test_an_unfilled_placeholder_is_refused(self):
        self.assertIsNone(faq_answer._validate(
            self.good(answer="Hello {name}, we help teams like yours with this work every day."),
            self.allowed))

    def test_html_in_a_plain_text_mail_is_refused(self):
        self.assertIsNone(faq_answer._validate(
            self.good(answer="<p>We help operations teams plan inventory across warehouses.</p>"),
            self.allowed))

    def test_an_unanswerable_verdict_is_respected(self):
        self.assertIsNone(faq_answer._validate(self.good(answerable=False), self.allowed))


class KnowledgeBuildingTests(unittest.TestCase):
    """Only stored fields become answerable knowledge."""

    def test_an_empty_profile_offers_nothing_to_answer_from(self):
        text, ids = faq_answer.build_knowledge(None)
        self.assertEqual((text, ids), ("", set()))
        text, ids = faq_answer.build_knowledge(BusinessProfile(tenant_id="t"))
        self.assertEqual(ids, set())

    def test_stored_faqs_services_and_description_become_citable_ids(self):
        profile = BusinessProfile(
            tenant_id="t", description="We plan inventory.", website="https://acme.test",
            faqs=[{"question": "What do you do?", "answer": "Inventory planning."}],
            services=[{"name": "Forecasting", "description": "Demand forecasts."}],
            value_propositions=["Fewer stockouts"])
        text, ids = faq_answer.build_knowledge(profile)
        self.assertEqual(ids, {"faq:0", "description", "service:0", "value:0", "website"})
        self.assertIn("Inventory planning.", text)

    def test_a_malformed_faq_entry_is_skipped_not_guessed_at(self):
        profile = BusinessProfile(tenant_id="t", faqs=[{"question": "Only a question"}, "not a dict"],
                                  description="We plan inventory.")
        _, ids = faq_answer.build_knowledge(profile)
        self.assertEqual(ids, {"description"})


# ── Against a real database ──────────────────────────────────

class RecoveryApprovalAndFaqTests(base.RecoveryDatabaseTests):
    """Review and answering, against a real database.

    One class rather than three: each of these inherits the whole recovery suite
    from its parent, so splitting them would re-run that suite once per class for
    no extra coverage. Nothing is switched on in setUp for the same reason — the
    inherited tests must still see the ordinary configuration, so a test that
    needs review or stored knowledge turns it on itself.
    """

    async def require_approval(self):
        """Make this campaign hold every AI-written email for a person."""
        self.campaign.recovery_require_approval = True
        await self.db.commit()

    async def ensure_profile(self, **overrides):
        """The workspace's approved knowledge, created or updated in place.

        Updated rather than inserted because `business_profiles.tenant_id` is
        unique and an inherited test may already have made one.
        """
        profile = (await self.db.execute(select(BusinessProfile).where(
            BusinessProfile.tenant_id == self.tenant.id))).scalar_one_or_none()
        if not profile:
            profile = BusinessProfile(tenant_id=self.tenant.id)
            self.db.add(profile)
        fields = {
            "company_name": "ACME",
            "description": "We plan inventory for warehouses.",
            "website": "https://acme.test",
            "validation_status": "approved",
            "faqs": [{"question": "What do you do?",
                      "answer": "We plan inventory across multiple warehouses."}],
            "services": [{"name": "Forecasting",
                          "description": "Demand forecasts from your own history."}],
        }
        fields.update(overrides)
        for name, value in fields.items():
            setattr(profile, name, value)
        await self.db.commit()
        return profile

    async def pending_drafts(self):
        return list((await self.db.execute(select(EmailMessage).where(
            EmailMessage.approval_status == "pending"))).scalars().all())

    async def audit_actions(self):
        return [a.action for a in (await self.db.execute(select(AuditLog))).scalars().all()]

    async def faq_messages(self):
        return [m for m in await self.emails() if m.message_type == "recovery_faq_answer"]

    async def ask(self, lead, workflow, question, *, answer=None):
        """Deliver a question, with the answering model stubbed to `answer`."""
        target = "app.services.faq_answer.gemini_service.generate_object"
        stub = (AsyncMock(return_value=answer) if answer is not None
                else AsyncMock(side_effect=Exception("model offline")))
        with patch(target, new=stub):
            return await self.deliver_reply(lead, workflow, question, "ASKING_QUESTION",
                                            questions=[question])

    def model_answer(self, **kw):
        payload = {"answerable": True, "sensitive": False, "unsupported": [], "confidence": 0.94,
                   "answer": "We plan inventory across multiple warehouses, using demand forecasts "
                             "built from your own history. That is the whole of it.",
                   "sources": ["faq:0", "service:0"]}
        payload.update(kw)
        return payload

    # ── the approval queue ───────────────────────────────────────────────────

    async def test_the_first_email_waits_for_a_person_and_the_outbox_ignores_it(self):
        await self.require_approval()
        _, workflow = await self.start_sequence()
        await self.db.refresh(workflow)
        self.assertEqual(workflow.status, "awaiting_approval")
        # The clock is stopped: nothing may be sent on top of an unsent email.
        self.assertIsNone(workflow.next_followup_at)

        drafts = await self.pending_drafts()
        self.assertEqual(len(drafts), 1)
        self.assertIsNone(drafts[0].next_attempt_at)

        await self.send_queued()
        await self.db.commit()
        await self.db.refresh(drafts[0])
        self.assertEqual(drafts[0].delivery_status, "queued")
        self.assertIsNone(drafts[0].sent_at)
        self.assertIn("recovery.approval_requested", await self.audit_actions())

    async def test_approving_sends_it_and_restarts_the_sequence(self):
        await self.require_approval()
        _, workflow = await self.start_sequence()
        draft = (await self.pending_drafts())[0]

        response = await self.client.post(f"/recovery/approvals/{draft.id}/approve",
                                          json={"note": "Reads fine"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["approvalStatus"], "approved")

        await self.send_queued()
        await self.db.commit()
        await self.db.refresh(draft)
        await self.db.refresh(workflow)
        self.assertEqual(draft.delivery_status, "sent")
        self.assertEqual(draft.approved_by_user_id, self.user.id)
        self.assertEqual(draft.review_note, "Reads fine")
        self.assertEqual(workflow.status, "waiting_reply")
        self.assertIsNotNone(workflow.next_followup_at)
        self.assertIn("recovery.draft_approved", await self.audit_actions())

    async def test_rejecting_never_sends_it_and_hands_the_lead_back(self):
        await self.require_approval()
        lead, workflow = await self.start_sequence()
        draft = (await self.pending_drafts())[0]

        response = await self.client.post(f"/recovery/approvals/{draft.id}/reject",
                                          json={"note": "Wrong angle"})
        self.assertEqual(response.status_code, 200)

        await self.send_queued()
        await self.db.commit()
        await self.db.refresh(draft)
        await self.db.refresh(workflow)
        await self.db.refresh(lead)
        self.assertEqual(draft.approval_status, "rejected")
        self.assertIsNone(draft.sent_at)
        self.assertIn(workflow.status, recovery.TERMINAL_STATUSES)
        self.assertEqual(lead.status, "handed_off")
        self.assertIn("recovery.draft_rejected", await self.audit_actions())

    async def test_editing_a_draft_makes_it_the_reviewers_words(self):
        await self.require_approval()
        await self.start_sequence()
        draft = (await self.pending_drafts())[0]

        response = await self.client.patch(f"/recovery/approvals/{draft.id}",
                                           json={"subject": "A better subject",
                                                 "body": "Rewritten by a person entirely."})
        self.assertEqual(response.status_code, 200)
        await self.db.refresh(draft)
        self.assertEqual(draft.subject, "A better subject")
        self.assertEqual(draft.body_text, "Rewritten by a person entirely.")
        # The lead history must not credit the AI with a human's sentence.
        self.assertEqual(draft.authored_by, "user")
        self.assertIn("recovery.draft_edited", await self.audit_actions())

    async def test_the_edited_text_is_what_actually_gets_sent(self):
        await self.require_approval()
        await self.start_sequence()
        draft = (await self.pending_drafts())[0]
        await self.client.patch(f"/recovery/approvals/{draft.id}",
                                json={"subject": "Edited", "body": "The edited body wins."})
        await self.client.post(f"/recovery/approvals/{draft.id}/approve", json={})

        sent: dict = {}
        with patch("app.services.email_outbox.get_provider") as provider:
            provider.return_value.configured.return_value = True

            async def capture(message):
                sent["subject"], sent["body"] = message.subject, message.body_text
                return SendResult(provider_message_id="prov_edit")

            provider.return_value.send = AsyncMock(side_effect=capture)
            await email_outbox.tick()
        self.assertEqual(sent["subject"], "Edited")
        self.assertEqual(sent["body"], "The edited body wins.")

    async def test_a_decided_draft_cannot_be_edited_or_decided_twice(self):
        await self.require_approval()
        await self.start_sequence()
        draft = (await self.pending_drafts())[0]
        await self.client.post(f"/recovery/approvals/{draft.id}/approve", json={})

        self.assertEqual((await self.client.patch(
            f"/recovery/approvals/{draft.id}", json={"subject": "x", "body": "y"})).status_code, 400)
        self.assertEqual((await self.client.post(
            f"/recovery/approvals/{draft.id}/approve", json={})).status_code, 400)
        self.assertEqual((await self.client.post(
            f"/recovery/approvals/{draft.id}/reject", json={})).status_code, 400)

    async def test_an_opt_out_between_writing_and_approving_blocks_the_send(self):
        await self.require_approval()
        lead, _ = await self.start_sequence()
        draft = (await self.pending_drafts())[0]
        await recovery.suppress(self.db, self.tenant.id, lead.email, "unsubscribe")
        await self.db.commit()

        response = await self.client.post(f"/recovery/approvals/{draft.id}/approve", json={})
        self.assertEqual(response.status_code, 400)
        await self.db.refresh(draft)
        self.assertEqual(draft.approval_status, "pending")

    async def test_the_queue_lists_only_this_workspaces_drafts(self):
        await self.require_approval()
        await self.start_sequence()
        listing = (await self.client.get("/recovery/approvals")).json()
        self.assertEqual(len(listing["drafts"]), 1)
        self.assertEqual(listing["pendingCount"], 1)
        self.assertEqual(listing["drafts"][0]["approvalStatus"], "pending")

    async def test_another_tenant_can_neither_see_nor_decide_the_draft(self):
        await self.require_approval()
        await self.start_sequence()
        draft = (await self.pending_drafts())[0]
        headers = await self.intruder_headers("rival-approvals@example.invalid")

        self.assertEqual((await self.client.get(f"/recovery/approvals/{draft.id}",
                                                headers=headers)).status_code, 404)
        self.assertEqual((await self.client.patch(f"/recovery/approvals/{draft.id}", headers=headers,
                                                  json={"subject": "x", "body": "y"})).status_code, 404)
        self.assertEqual((await self.client.post(f"/recovery/approvals/{draft.id}/approve",
                                                 headers=headers, json={})).status_code, 404)
        self.assertEqual((await self.client.post(f"/recovery/approvals/{draft.id}/reject",
                                                 headers=headers, json={})).status_code, 404)
        self.assertEqual((await self.client.get("/recovery/approvals",
                                                headers=headers)).json()["drafts"], [])
        # And it is still exactly as it was.
        await self.db.refresh(draft)
        self.assertEqual(draft.approval_status, "pending")

    async def test_the_queue_needs_a_signed_in_user(self):
        await self.require_approval()
        await self.start_sequence()
        draft = (await self.pending_drafts())[0]
        self.assertIn((await self.client.get(
            "/recovery/approvals", headers={"Authorization": ""})).status_code, (401, 403))
        self.assertIn((await self.client.post(
            f"/recovery/approvals/{draft.id}/approve",
            headers={"Authorization": ""}, json={})).status_code, (401, 403))

    # ── answering a question ─────────────────────────────────────────────────

    async def test_a_covered_question_is_answered_from_stored_knowledge(self):
        await self.ensure_profile()
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.ask(lead, workflow, "What exactly do you do?", answer=self.model_answer())

        await self.db.refresh(workflow)
        messages = await self.faq_messages()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].approval_status, "not_required")
        # The reviewer can see what the answer leaned on.
        self.assertEqual(messages[0].answer_sources, ["faq:0", "service:0"])
        self.assertEqual(workflow.status, "waiting_reply")
        self.assertNotIn(workflow.status, recovery.TERMINAL_STATUSES)
        self.assertIn("recovery.question_answered", await self.audit_actions())

    async def test_a_pricing_question_is_never_answered_even_with_knowledge_stored(self):
        await self.ensure_profile()
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        # The model is stubbed to answer confidently; the topic gate runs first.
        await self.ask(lead, workflow, "What would this cost us per month?",
                       answer=self.model_answer())

        await self.db.refresh(workflow)
        self.assertEqual(await self.faq_messages(), [])
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_COMPLEX_QUESTION)
        self.assertIn(workflow.status, recovery.TERMINAL_STATUSES)

    async def test_an_ungrounded_answer_is_refused_and_a_person_takes_over(self):
        await self.ensure_profile()
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.ask(lead, workflow, "What exactly do you do?",
                       answer=self.model_answer(sources=["faq:99"]))

        await self.db.refresh(workflow)
        self.assertEqual(await self.faq_messages(), [])
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_COMPLEX_QUESTION)

    async def test_an_answer_making_a_promise_is_refused(self):
        await self.ensure_profile()
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.ask(lead, workflow, "What exactly do you do?",
                       answer=self.model_answer(
                           answer="We plan inventory and guarantee a 30% reduction in stockouts."))

        await self.db.refresh(workflow)
        self.assertEqual(await self.faq_messages(), [])
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_COMPLEX_QUESTION)

    async def test_a_workspace_with_no_stored_knowledge_never_answers(self):
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.ask(lead, workflow, "What exactly do you do?", answer=self.model_answer())

        await self.db.refresh(workflow)
        self.assertEqual(await self.faq_messages(), [])
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_COMPLEX_QUESTION)

    async def test_a_model_failure_hands_over_rather_than_guessing(self):
        await self.ensure_profile()
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        await self.ask(lead, workflow, "What exactly do you do?")  # the model raises

        await self.db.refresh(workflow)
        self.assertEqual(await self.faq_messages(), [])
        self.assertIn(workflow.status, recovery.TERMINAL_STATUSES)

    async def test_the_platform_switch_restores_the_old_handover_behaviour(self):
        await self.ensure_profile()
        lead, workflow = await self.start_sequence()
        await self.send_queued()
        await self.db.commit()
        with patch.object(settings, "recovery_faq_autoanswer", False):
            await self.ask(lead, workflow, "What exactly do you do?", answer=self.model_answer())

        await self.db.refresh(workflow)
        self.assertEqual(await self.faq_messages(), [])
        self.assertEqual(workflow.handover_reason, recovery.HANDOVER_COMPLEX_QUESTION)

    async def test_an_answer_goes_through_review_when_the_campaign_asks_for_it(self):
        await self.ensure_profile()
        await self.require_approval()
        lead, workflow = await self.start_sequence()
        first = (await self.pending_drafts())[0]
        await self.client.post(f"/recovery/approvals/{first.id}/approve", json={})
        await self.send_queued()
        await self.db.commit()

        await self.ask(lead, workflow, "What exactly do you do?", answer=self.model_answer())
        await self.db.refresh(workflow)
        messages = await self.faq_messages()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].approval_status, "pending")
        self.assertEqual(workflow.status, "awaiting_approval")
        # And it stays put until somebody releases it.
        await self.send_queued()
        await self.db.commit()
        await self.db.refresh(messages[0])
        self.assertIsNone(messages[0].sent_at)

    # ── the numbers the analytics screen reads ───────────────────────────────

    async def test_stats_expose_the_review_and_answering_counters(self):
        await self.require_approval()
        await self.start_sequence()

        stats = (await self.client.get("/recovery/stats")).json()
        for key in ("immediateDrops", "emailsSent", "replies", "positiveReplies",
                    "callbacksScheduled", "recoveredLeads", "noResponse", "optedOut",
                    "bounced", "needsHuman", "awaitingApproval", "pendingApprovals",
                    "questionsAnswered"):
            self.assertIn(key, stats)
        self.assertEqual(stats["immediateDrops"], 1)
        self.assertEqual(stats["awaitingApproval"], 1)
        self.assertEqual(stats["pendingApprovals"], 1)
        self.assertEqual(stats["emailsSent"], 0)

    async def test_another_workspace_sees_none_of_the_recovery_numbers(self):
        await self.start_sequence()
        headers = await self.intruder_headers("rival-stats@example.invalid")
        stats = (await self.client.get("/recovery/stats", headers=headers)).json()
        self.assertEqual(stats["immediateDrops"], 0)
        self.assertEqual(stats["pendingApprovals"], 0)

    async def intruder_headers(self, email: str) -> dict[str, str]:
        """A signed-in user belonging to a different workspace."""
        other = Tenant(name="Rival")
        self.db.add(other)
        await self.db.flush()
        intruder = fixtures.User(tenant_id=other.id, name="Rival", email=email,
                                 password_hash="unused", role="owner")
        self.db.add(intruder)
        await self.db.commit()
        tokens = await fixtures.start_session(self.db, intruder)
        await self.db.commit()
        return {"Authorization": f"Bearer {tokens['token']}"}


if __name__ == "__main__":
    unittest.main()
