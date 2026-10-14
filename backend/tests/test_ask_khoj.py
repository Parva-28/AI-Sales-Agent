"""Ask KHOJ, the in-app help.

Answers come only from the written guide. The AI picks a topic and phrases it;
which page opens and which button lights up comes from the topic, so an id the
AI makes up points nowhere. With no AI configured the question is matched to a
topic by its words.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_ask_khoj.py -v
No AI request is made: the provider is replaced.
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from sqlalchemy import select

from app.models.db_models import UsageRecord
from app.services.gemini_service import gemini_service
from app.services.help_guide import TOPICS, match_topic, topics_for


class AskKhojTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def ask(self, question: str, ai=None, language="en"):
        """`ai`: None for no AI configured, a dict for its reply, an exception for a failure."""
        configured = patch.object(gemini_service, "is_configured", return_value=ai is not None)
        reply = AsyncMock(side_effect=ai) if isinstance(ai, Exception) else AsyncMock(return_value=ai)
        with configured, patch.object(gemini_service, "generate_object", new=reply):
            response = await self.client.post("/help/ask", json={"question": question, "language": language})
        self.last_prompt = reply.call_args.args[0] if reply.call_args else ""
        return response

    async def test_without_ai_the_question_is_matched_to_a_written_topic(self):
        body = (await self.ask("How do I upload my excel list?")).json()
        self.assertEqual(body["topicId"], "import_leads")
        self.assertEqual(body["source"], "guide")
        self.assertEqual((body["target"], body["path"]), ("dash.import", "/dashboard"))
        self.assertIn("5,000 rows", body["answer"], "the written answer is returned as it is")

    async def test_a_question_the_guide_does_not_cover_gets_no_made_up_answer(self):
        body = (await self.ask("What will the weather be tomorrow?")).json()
        self.assertIsNone(body["answer"])
        self.assertIsNone(body["target"])

    async def test_the_ai_phrases_the_answer_but_the_topic_decides_where_to_point(self):
        reply = {"topic_id": "start_campaign", "answer": "Campaigns खोलें और नया कैंपेन बनाएँ।"}
        response = await self.ask("मेरे लीड्स को कॉल कैसे करें?", ai=reply, language="hi")
        body = response.json()
        self.assertEqual(body["source"], "ai")
        self.assertEqual(body["answer"], reply["answer"])
        self.assertEqual(body["target"], "nav.campaigns")
        self.assertIn("Hindi", self.last_prompt, "asked to answer in the person's language")
        usage = (await self.db.execute(select(UsageRecord).where(UsageRecord.kind == "ai_request"))).scalars().all()
        self.assertEqual(len(usage), 1, "an AI answer is counted as AI usage")

    async def test_an_answer_in_the_wrong_language_is_asked_again_of_the_stronger_model(self):
        english = {"topic_id": "import_leads", "answer": "Press Import leads on your Overview."}
        gujarati = {"topic_id": "import_leads", "answer": "તમારા Overview પર Import leads દબાવો અને ફાઇલ અપલોડ કરો."}
        reply = AsyncMock(side_effect=[english, gujarati])
        with patch.object(gemini_service, "is_configured", return_value=True), \
                patch.object(gemini_service, "generate_object", new=reply):
            body = (await self.client.post("/help/ask", json={"question": "યાદી કેવી રીતે ઉમેરું?", "language": "gu"})).json()
        self.assertEqual(body["answer"], gujarati["answer"])
        self.assertEqual([c.kwargs["fast"] for c in reply.call_args_list], [True, False],
                         "the quickest model first, then the strongest")

    async def test_when_no_model_answers_in_their_language_the_guide_is_shown_as_the_guide(self):
        english = {"topic_id": "import_leads", "answer": "Press Import leads on your Overview."}
        with patch.object(gemini_service, "is_configured", return_value=True), \
                patch.object(gemini_service, "generate_object", new=AsyncMock(return_value=english)):
            body = (await self.client.post("/help/ask", json={"question": "યાદી કેવી રીતે ઉમેરું?", "language": "gu"})).json()
        self.assertEqual(body["source"], "guide", "the app then says it is the English help guide")
        self.assertIn("5,000 rows", body["answer"])

    async def test_a_topic_the_ai_invents_points_nowhere(self):
        body = (await self.ask("Delete all my data", ai={"topic_id": "delete_everything", "answer": "Sure."})).json()
        self.assertIsNone(body["target"])
        self.assertIsNone(body["path"])
        self.assertIsNone(body["topicId"])

    async def test_when_the_ai_fails_the_written_guide_still_answers(self):
        body = (await self.ask("How can I import a csv?", ai=RuntimeError("provider down"))).json()
        self.assertEqual(body["source"], "guide")
        self.assertEqual(body["topicId"], "import_leads")

    async def test_the_ai_is_told_truthfully_why_calling_is_locked(self):
        self.tenant.calling_enabled = False
        await self.db.commit()
        await self.ask("Why can't I call?", ai={"topic_id": "calling_locked", "answer": "Calling is not on your plan."})
        self.assertIn("not part of this workspace's plan", self.last_prompt)

    async def test_people_looking_for_work_get_their_own_guide(self):
        self.tenant.account_type = "individual"
        await self.db.commit()
        body = (await self.ask("How do I find a new gig?")).json()
        self.assertEqual(body["topicId"], "find_work")
        ids = {t.id for t in topics_for("individual")}
        self.assertNotIn("start_campaign", ids, "a freelancer has no campaigns")

    async def test_a_very_long_question_is_refused(self):
        self.assertEqual((await self.ask("x" * 301)).status_code, 422)


class GuideTests(unittest.TestCase):
    def test_every_topic_points_at_something_the_app_draws(self):
        # Menu items carry `nav.*`, Overview buttons `dash.*`, Settings tabs `tab.*`.
        for topic in TOPICS:
            if topic.target:
                self.assertRegex(topic.target, r"^(nav|dash|tab|topbar)\.", topic.id)
            if topic.target and topic.target.startswith("tab."):
                self.assertTrue(topic.path and topic.path.startswith("/settings?tab="), topic.id)

    def test_words_match_the_closest_topic(self):
        company = topics_for("business")
        self.assertEqual(match_topic("put the call through to a real person", company).id, "live_transfer")
        self.assertEqual(match_topic("stop calling this number", company).id, "do_not_call")
        self.assertEqual(match_topic("where are the transcripts of my calls", company).id, "call_results")
        self.assertEqual(match_topic("Why is AI calling locked?", company).id, "calling_locked")
        self.assertEqual(match_topic("How do I update my profile?", topics_for("individual")).id, "my_profile")


if __name__ == "__main__":
    unittest.main()
