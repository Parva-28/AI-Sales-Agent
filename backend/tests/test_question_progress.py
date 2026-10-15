"""Qualifying questions: the agent moves on only after a satisfactory answer.

The model judges whether the prospect's last reply answered the question put last
("answered"); code moves the call on from that judgement. A question is given up on
only after QUESTION_TRIES attempts, and is recorded as given up on. Short, unsure
phone speech is asked to be repeated before it counts as anything.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_question_progress.py -v
No request leaves the machine.
"""
import unittest
from types import SimpleNamespace

import test_billing_campaign_safety as fixtures  # noqa: F401  first: points the app at a scratch database

from app.routers import twilio_webhooks
from app.services.voice_agent import QUESTION_TRIES, question_plan, question_state_of, record_question_turn

QUESTIONS = ["What is driving this now?", "What timeline are you working towards?", "Who decides?"]


def call(state=None, transcript=None):
    return SimpleNamespace(question_state=state or {}, transcript=transcript or [])


def turn(answered, intent="continue"):
    return {"reply": "x", "intent": intent, "answered": answered, "kind": None}


class QuestionProgressTests(unittest.TestCase):
    def test_a_satisfactory_answer_moves_on_to_the_next_question(self):
        c = call({"asked": 0, "next": 0, "tries": 0, "skipped": []})
        record_question_turn(c, turn(True), QUESTIONS)
        self.assertEqual(c.question_state["asked"], 1)
        self.assertEqual(c.question_state["next"], 1)

    def test_an_unsatisfactory_answer_asks_the_same_question_again(self):
        c = call({"asked": 0, "next": 0, "tries": 0, "skipped": []})
        record_question_turn(c, turn(False), QUESTIONS)
        self.assertEqual(c.question_state["asked"], 0, "the same question, not the next one")
        self.assertEqual(c.question_state["tries"], 1)
        self.assertEqual(c.question_state["skipped"], [])

    def test_noise_or_no_judgement_is_not_an_answer(self):
        c = call({"asked": 1, "next": 1, "tries": 0, "skipped": []})
        record_question_turn(c, turn(None), QUESTIONS)
        self.assertEqual(c.question_state["asked"], 1, "a missing judgement never moves the call on")
        self.assertEqual(c.question_state["tries"], 1)

    def test_a_question_is_given_up_on_only_after_the_last_try_and_is_recorded(self):
        c = call({"asked": 0, "next": 0, "tries": QUESTION_TRIES - 1, "skipped": []})
        record_question_turn(c, turn(False), QUESTIONS)
        self.assertEqual(c.question_state["skipped"], [QUESTIONS[0]], "given up on, and recorded")
        self.assertEqual(c.question_state["asked"], 1, "and only then the next question is put")
        self.assertEqual(c.question_state["tries"], 0)

    def test_the_last_question_answered_leaves_nothing_to_ask(self):
        c = call({"asked": 2, "next": 2, "tries": 0, "skipped": []})
        record_question_turn(c, turn(True), QUESTIONS)
        self.assertIsNone(c.question_state["asked"])
        self.assertEqual(c.question_state["next"], 3)

    def test_a_closing_line_asks_no_question(self):
        c = call({"asked": 0, "next": 0, "tries": 0, "skipped": []})
        record_question_turn(c, turn(True, intent="interested"), QUESTIONS)
        self.assertIsNone(c.question_state["asked"])

    def test_the_first_question_waits_for_the_prospect_to_agree_to_talk(self):
        c = call({})
        record_question_turn(c, turn(False), QUESTIONS)
        self.assertIsNone(c.question_state.get("asked") if c.question_state else None)
        record_question_turn(c, turn(True), QUESTIONS)
        self.assertEqual(c.question_state["asked"], 0)

    def test_lines_that_are_not_question_turns_leave_progress_alone(self):
        c = call({"asked": 0, "next": 0, "tries": 0, "skipped": []})
        record_question_turn(c, {**turn(True), "kind": "language_clarify"}, QUESTIONS)
        self.assertEqual(c.question_state["asked"], 0)

    def test_the_plan_tells_the_model_both_branches_and_the_retry(self):
        plan = question_plan(QUESTIONS, {"asked": 0, "next": 0, "tries": 0})
        self.assertIn(QUESTIONS[1], plan, "a real answer moves to the next question")
        self.assertIn(QUESTIONS[0], plan, "a non-answer asks the same question again")
        self.assertIn("answered", plan)
        last = question_plan(QUESTIONS, {"asked": 0, "next": 0, "tries": QUESTION_TRIES - 1})
        self.assertIn("come back to that", last, "on the last try the agent does not ask it again")

    def test_state_read_from_storage_is_complete_even_when_empty(self):
        state = question_state_of(None)
        self.assertEqual(state, {"next": 0, "asked": None, "tries": 0, "skipped": []})


class UnclearSpeechTests(unittest.TestCase):
    def setUp(self):
        self.original = twilio_webhooks.settings.speech_min_confidence
        twilio_webhooks.settings.speech_min_confidence = 0.5

    def tearDown(self):
        twilio_webhooks.settings.speech_min_confidence = self.original

    def test_a_word_the_recognizer_is_unsure_of_is_asked_again_once(self):
        c = call(transcript=[])
        self.assertTrue(twilio_webhooks._unclear("hmm", "0.3", c))

    def test_a_confident_or_longer_answer_is_taken(self):
        c = call(transcript=[])
        self.assertFalse(twilio_webhooks._unclear("hmm", "0.9", c))
        self.assertFalse(twilio_webhooks._unclear("we need it by next quarter", "0.3", c))

    def test_after_asking_to_repeat_the_next_unsure_word_is_accepted(self):
        c = call(transcript=[{"speaker": "agent", "text": "Sorry", "kind": "unclear"}])
        self.assertFalse(twilio_webhooks._unclear("yes", "0.3", c), "asked once already; no endless loop")

    def test_missing_confidence_is_never_treated_as_unclear(self):
        self.assertFalse(twilio_webhooks._unclear("yes", None, call(transcript=[])))


if __name__ == "__main__":
    unittest.main()
