"""Key chaining: several keys per AI provider (and for Sarvam and Tavily), used in turn.

A rate-limited key rests while the next one answers; a refused key rests for
longer; a model that is busy for everyone is skipped on every key; when all of a
provider's keys are out, the next provider answers. Work a person is waiting on
goes to the fast order.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -p test_key_chaining.py -v
No request leaves the machine: every provider call is replaced.
"""
import json
import os
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from app.services import tavily
from app.services import voice_service as voice
from app.services.gemini_service import GROQ_FAST_MODELS, GROQ_MODELS, TransientAIError, UnifiedLLMService
from app.services.key_pool import KeyPool

NO_KEYS = {f"{p}_API_{s}": "" for p in ("GEMINI", "OPENROUTER", "GROQ", "OPENAI") for s in ("KEY", "KEYS")}
BASE = {**NO_KEYS, "AI_PROVIDER": "auto", "AI_MODEL": "", "AI_PROVIDER_ORDER": "", "AI_FAST_PROVIDER_ORDER": "",
        "OPENROUTER_MODELS": ""}


def env(**values):
    return patch.dict(os.environ, {**BASE, **values})


class Recorder:
    """Stands in for one provider's API: answers, or fails with the status set for a key or model."""

    def __init__(self, fail: dict | None = None):
        self.fail = fail or {}
        self.asked: list[tuple[str, str]] = []

    async def __call__(self, api_url=None, api_key=None, model=None, prompt=None, extra_headers=None,
                       extra_payload=None, timeout=None):
        self.asked.append((api_key, model))
        status = self.fail.get(api_key) or self.fail.get(model)
        if status:
            raise TransientAIError(f"AI API Error ({status})", status)
        return '{"ok": true}'


class KeyRoutingTests(unittest.TestCase):
    def test_keys_come_from_both_variables_split_and_each_once(self):
        with env(GROQ_API_KEY="gsk_a", GROQ_API_KEYS="gsk_b, gsk_c,gsk_a"):
            self.assertEqual(UnifiedLLMService()._keys("groq"), ["gsk_b", "gsk_c", "gsk_a"])

    def test_a_key_in_the_wrong_variable_goes_to_its_own_provider(self):
        with env(GEMINI_API_KEYS="AQ.one,gsk_groq,sk-or-v1-router"):
            service = UnifiedLLMService()
            self.assertEqual(service._keys("gemini"), ["AQ.one"])
            self.assertEqual(service._keys("groq"), ["gsk_groq"])
            self.assertEqual(service._keys("openrouter"), ["sk-or-v1-router"])

    def test_the_fast_order_is_used_for_work_someone_is_waiting_on(self):
        with env(GEMINI_API_KEYS="AQ.g", GROQ_API_KEYS="gsk_q", OPENROUTER_API_KEYS="sk-or-r",
                 AI_PROVIDER_ORDER="gemini,openrouter,groq", AI_FAST_PROVIDER_ORDER="groq,gemini"):
            service = UnifiedLLMService()
            self.assertEqual(service._provider_chain(), ["gemini", "openrouter", "groq"])
            self.assertEqual(service._provider_chain(fast=True), ["groq", "gemini", "openrouter"],
                             "a provider left out of the order is still a standby")

    def test_without_an_order_the_built_in_order_stays(self):
        with env(GEMINI_API_KEYS="AQ.g", GROQ_API_KEYS="gsk_q"):
            self.assertEqual(UnifiedLLMService()._provider_chain(), ["groq", "gemini"])


class KeyTurnTests(unittest.IsolatedAsyncioTestCase):
    async def ask(self, service, recorder, provider="groq", fast=False):
        with patch.object(service, "_call_openai_compatible", new=recorder):
            return await service._generate_with(provider, "Return json", fast)

    async def test_requests_take_turns_across_keys(self):
        with env(GROQ_API_KEYS="gsk_1,gsk_2,gsk_3"):
            service, recorder = UnifiedLLMService(), Recorder()
            for _ in range(3):
                await self.ask(service, recorder)
        self.assertEqual(sorted(key for key, _ in recorder.asked), ["gsk_1", "gsk_2", "gsk_3"])

    async def test_a_rate_limited_key_rests_and_the_next_answers(self):
        with env(GROQ_API_KEYS="gsk_1,gsk_2"):
            service, recorder = UnifiedLLMService(), Recorder({"gsk_1": 429})
            self.assertEqual(await self.ask(service, recorder), '{"ok": true}')
            self.assertEqual(recorder.asked, [("gsk_1", GROQ_MODELS[0]), ("gsk_2", GROQ_MODELS[0])],
                             "the same model on the next key, before a lesser model")
            recorder.asked.clear()
            await self.ask(service, recorder)
        self.assertEqual(recorder.asked, [("gsk_2", GROQ_MODELS[0])], "the resting key is not asked again")

    async def test_a_refused_key_rests_for_every_model(self):
        with env(GROQ_API_KEYS="gsk_bad,gsk_good"):
            service, recorder = UnifiedLLMService(), Recorder({"gsk_bad": 401})
            await self.ask(service, recorder)
            self.assertTrue(service._pools["groq"].resting("gsk_bad", GROQ_MODELS[1]))

    async def test_a_model_busy_for_everyone_is_skipped_on_every_key(self):
        with env(GROQ_API_KEYS="gsk_1,gsk_2"):
            service, recorder = UnifiedLLMService(), Recorder({GROQ_MODELS[0]: 503})
            await self.ask(service, recorder)
        self.assertEqual([m for _, m in recorder.asked], [GROQ_MODELS[0], GROQ_MODELS[1]],
                         "a busy model is not tried on the second key; the next model is")

    async def test_the_fast_order_starts_with_the_quickest_model(self):
        with env(GROQ_API_KEYS="gsk_1"):
            service, recorder = UnifiedLLMService(), Recorder()
            await self.ask(service, recorder, fast=True)
        self.assertEqual(recorder.asked[0][1], GROQ_FAST_MODELS[0])

    async def test_when_every_key_is_out_the_next_provider_answers(self):
        with env(GROQ_API_KEYS="gsk_1,gsk_2", OPENROUTER_API_KEYS="sk-or-1", AI_PROVIDER_ORDER="groq,openrouter"):
            service = UnifiedLLMService()
            recorder = Recorder({"gsk_1": 429, "gsk_2": 429})
            with patch.object(service, "_call_openai_compatible", new=recorder):
                self.assertEqual(await service._generate("Return json"), '{"ok": true}')
        self.assertEqual(recorder.asked[-1], ("sk-or-1", "openai/gpt-4o-mini"))

    async def test_gemini_is_asked_with_each_requests_own_key(self):
        with env(GEMINI_API_KEYS="AQ.one,AQ.two"):
            service = UnifiedLLMService()
            used = []

            async def gemini(key, model, prompt, timeout):
                used.append(key)
                return "{}"

            with patch.object(service, "_call_gemini", side_effect=gemini):
                await service._generate_with("gemini", "Return json")
                await service._generate_with("gemini", "Return json")
        self.assertEqual(sorted(used), ["AQ.one", "AQ.two"])


class SarvamKeyTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_refused_sarvam_key_hands_over_to_the_next(self):
        seen = []

        async def post(self, url, headers=None, **kwargs):
            seen.append(headers["api-subscription-key"])
            if headers["api-subscription-key"] == "sk_old":
                return httpx.Response(403, json={"error": {"message": "Invalid"}})
            return httpx.Response(200, json={"audios": ["UklGRg=="]})

        with patch.object(voice, "_keys", KeyPool("sarvam")), \
                patch.object(voice.settings, "sarvam_api_keys", "sk_old,sk_new"), \
                patch.object(voice.settings, "sarvam_api_key", ""), \
                patch.object(httpx.AsyncClient, "post", new=post):
            audio = await voice.voice_service.text_to_speech("नमस्ते", "hi-IN")
            again = await voice.voice_service.text_to_speech("नमस्ते", "hi-IN")
        self.assertEqual((audio, again), ("UklGRg==", "UklGRg=="))
        self.assertEqual(seen.count("sk_old"), 1, "a refused key rests instead of being asked every time")


class TavilyKeyTests(unittest.IsolatedAsyncioTestCase):
    def client(self, statuses: dict[str, int], seen: list[str]) -> httpx.AsyncClient:
        """Tavily's search, answering each key with its status (200 if not listed)."""
        def answer(request: httpx.Request) -> httpx.Response:
            key = json.loads(request.content)["api_key"]
            seen.append(key)
            status = statuses.get(key, 200)
            return httpx.Response(status, json={"results": [{"url": "https://acme.example/"}]} if status == 200 else
                                  {"detail": {"error": "This request exceeds your plan's set usage limit."}})
        return httpx.AsyncClient(transport=httpx.MockTransport(answer))

    async def test_a_used_up_key_rests_and_the_next_one_searches(self):
        seen: list[str] = []
        with patch.object(tavily, "_keys", KeyPool("tavily")), \
                patch.object(tavily.settings, "tavily_api_key", "tvly-old, tvly-new"):
            async with self.client({"tvly-old": 432}, seen) as client:
                first = await tavily.search(client, {"query": "need a web developer"})
                second = await tavily.search(client, {"query": "need a web developer"})
        self.assertEqual((first.status_code, second.status_code), (200, 200))
        self.assertEqual(seen.count("tvly-old"), 1, "a key whose plan is used up is not asked again straight away")
        self.assertEqual(seen.count("tvly-new"), 2)

    async def test_when_every_key_is_used_up_the_last_answer_is_returned(self):
        seen: list[str] = []
        with patch.object(tavily, "_keys", KeyPool("tavily")), \
                patch.object(tavily.settings, "tavily_api_key", "tvly-a,tvly-b"):
            async with self.client({"tvly-a": 432, "tvly-b": 432}, seen) as client:
                response = await tavily.search(client, {"query": "x"})
        self.assertEqual(response.status_code, 432, "the caller still sees why the search failed")
        self.assertEqual(sorted(seen), ["tvly-a", "tvly-b"])

    async def test_a_failed_search_is_not_retried_on_another_key(self):
        seen: list[str] = []
        with patch.object(tavily, "_keys", KeyPool("tavily")), \
                patch.object(tavily.settings, "tavily_api_key", "tvly-a,tvly-b"):
            async with self.client({"tvly-a": 400, "tvly-b": 400}, seen) as client:
                response = await tavily.search(client, {"query": ""})
        self.assertEqual((response.status_code, len(seen)), (400, 1), "a bad request is the request's fault, not the key's")


if __name__ == "__main__":
    unittest.main()
