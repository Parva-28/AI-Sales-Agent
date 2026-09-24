"""
Unified AI service — supports Google Gemini, OpenRouter, Groq, and OpenAI.
Automatically detects configured API keys and routes requests seamlessly.
"""

import asyncio
import json
import logging
import re
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Resolve prompt template directory
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def ensure_str_list(value: Any) -> List[str]:
    """Coerce a value into a flat list of non-empty strings.

    LLM output occasionally slips a nested list or a stray non-string item into
    what was asked for as a flat array of strings — this tolerates that instead
    of letting a Pydantic validation error crash the whole request.
    """
    if not isinstance(value, list):
        return []
    result: List[str] = []
    for item in value:
        if isinstance(item, str):
            if item.strip():
                result.append(item)
        elif isinstance(item, list):
            joined = "; ".join(str(x) for x in item if x)
            if joined:
                result.append(joined)
        elif item is not None:
            result.append(str(item))
    return result


def split_runaway_list(values: List[str], following_keys: tuple[str, ...]) -> tuple[List[str], Dict[str, List[str]]]:
    """Recover fields a model ran together into one array.

    A model that forgets to close an array does not produce invalid JSON — it keeps
    writing into the array it is already in, so the next field's name arrives as a
    list item:

        "suggested_questions": ["Q1", "Q2", "likely_objections", ":", "Objection 1 ..."]

    That parses cleanly and is silently wrong: the questions list grows junk and the
    objections list is empty. Anything at or after such a marker belongs to the field
    the marker names.

    Returns the cleaned list and whatever was recovered for the following keys.
    """
    def normalise(text: str) -> str:
        return re.sub(r"[^a-z]", "", text.lower())

    markers = {normalise(key): key for key in following_keys}
    clean: List[str] = []
    recovered: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for item in values:
        text = str(item).strip()
        if normalise(text) in markers:
            current = markers[normalise(text)]
            continue
        if not text.strip(" :-–—"):  # a lone separator the model left behind
            continue
        (recovered.setdefault(current, []) if current else clean).append(text)
    return clean, recovered


GROQ_MODELS = ("openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b")


def _groq_payload(model: str) -> dict | None:
    # gpt-oss models spend completion tokens on hidden reasoning before emitting
    # content; "low" keeps that overhead small so the JSON fits the token budget.
    # Qwen would otherwise print its reasoning ahead of the JSON.
    if "gpt-oss" in model:
        return {"reasoning_effort": "low"}
    if "qwen" in model:
        return {"reasoning_format": "hidden"}
    return None


class TransientAIError(RuntimeError):
    """A provider-side failure worth retrying elsewhere: a rate limit, an outage or a timeout.

    A malformed response is NOT transient — the same provider will usually get it
    right on a second attempt, so that is handled by the retry in _generate_json.
    """


class UnifiedLLMService:
    """Unified LLM service supporting multiple AI providers with automatic fallback."""

    def __init__(self):
        self._gemini_configured = False
        # model -> monotonic time until which it is skipped after exhausting its quota
        self._gemini_resting: Dict[str, float] = {}
        self._gemini_model = None

    def _provider_keys(self) -> Dict[str, str]:
        """Map each provider to the key that would be used for it, or "" if it has none.

        GEMINI_API_KEY is historically overloaded: people paste an OpenRouter,
        Groq or OpenAI key into it. Its prefix decides which provider it really
        belongs to, so a Groq key never ends up in an Authorization header sent
        to OpenAI.
        """
        import os
        gemini_key = os.getenv("GEMINI_API_KEY", settings.gemini_api_key) or ""
        return {
            "openrouter": (os.getenv("OPENROUTER_API_KEY", settings.openrouter_api_key) or ""
                           or (gemini_key if gemini_key.startswith("sk-or-") else "")),
            "groq": (os.getenv("GROQ_API_KEY", settings.groq_api_key) or ""
                     or (gemini_key if gemini_key.startswith("gsk_") else "")),
            "openai": (os.getenv("OPENAI_API_KEY", settings.openai_api_key) or ""
                       or (gemini_key if gemini_key.startswith("sk-") and not gemini_key.startswith("sk-or-") else "")),
            "gemini": (gemini_key if gemini_key and not gemini_key.startswith(("sk-or-", "gsk_", "sk-")) else ""),
        }

    def _detect_provider(self) -> str:
        """Detect which AI provider is configured."""
        import os
        provider = os.getenv("AI_PROVIDER", settings.ai_provider or "auto").lower()
        if provider in ["openrouter", "groq", "openai", "gemini"]:
            return provider

        keys = self._provider_keys()
        for name in ("openrouter", "groq", "openai", "gemini"):
            if keys[name]:
                return name
        return "none"

    def _provider_chain(self) -> List[str]:
        """The configured providers to try, best first.

        Free tiers rate-limit hard — Groq allows 8,000 tokens a minute — and a
        single 429 used to fail the whole request even when a second key was
        sitting in .env unused. Every other configured provider is a standby.
        """
        primary = self._detect_provider()
        if primary == "none":
            return []
        keys = self._provider_keys()
        return [primary] + [name for name in ("openrouter", "groq", "openai", "gemini")
                            if name != primary and keys[name]]

    def _load_prompt(self, filename: str) -> str:
        """Load a prompt template from the prompts directory."""
        path = PROMPTS_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Prompt template not found: {path}")
        return path.read_text(encoding="utf-8")

    def _parse_json_response(self, text: str) -> dict | list:
        """Parse JSON from AI response, handling markdown fences and surrounding text."""
        cleaned = text.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()

        # Try direct JSON parse
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Look for first [ or { and last ] or }
            start_bracket = cleaned.find("[")
            start_brace = cleaned.find("{")

            if start_bracket != -1 and (start_brace == -1 or start_bracket < start_brace):
                end_bracket = cleaned.rfind("]")
                if end_bracket != -1:
                    return json.loads(cleaned[start_bracket : end_bracket + 1])
            elif start_brace != -1:
                end_brace = cleaned.rfind("}")
                if end_brace != -1:
                    return json.loads(cleaned[start_brace : end_brace + 1])
            raise

    async def _call_openai_compatible(
        self,
        api_url: str,
        api_key: str,
        model: str,
        prompt: str,
        extra_headers: Optional[Dict[str, str]] = None,
        extra_payload: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Execute a completion via OpenAI-compatible endpoint (OpenRouter, Groq, OpenAI)."""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional B2B AI Sales analyst. Always return valid, well-structured JSON as requested.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"} if "json" in prompt.lower() else None,
        }
        if extra_payload:
            payload.update(extra_payload)
        # Remove None values
        payload = {k: v for k, v in payload.items() if v is not None}

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(api_url, headers=headers, json=payload)
            if resp.status_code != 200:
                logger.error("OpenAI-compatible API error %d: %s", resp.status_code, resp.text)
                message = f"AI API Error ({resp.status_code}): {resp.text}"
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise TransientAIError(message)
                raise RuntimeError(message)

            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            if not content:
                logger.error("OpenAI-compatible API returned empty content: %s", data)
                raise RuntimeError(
                    f"AI API returned an empty response (finish_reason: {data['choices'][0].get('finish_reason')}). "
                    "The model likely ran out of its output budget — try again or reduce prompt complexity."
                )
            return content

    async def _call_gemini(self, prompt: str) -> str:
        """Execute a completion via Google Generative AI SDK."""
        import google.generativeai as genai

        if not self._gemini_configured:
            genai.configure(api_key=settings.gemini_api_key)
            self._gemini_configured = True

        # Models that answered on the free tier (measured 24 Sep 2026), fastest first.
        # gemini-flash-latest now points at a model with a 5-a-minute free quota, and
        # the SDK retries a 429 for ~20 s before giving up, so it goes last; each
        # model has its own quota, so the others are real standbys. gemini-1.5-flash
        # is retired (404) and was removed.
        candidate_models = [m for m in dict.fromkeys([
            self._model_override("gemini"),
            "gemini-3.6-flash",
            "gemini-2.5-flash",
            "gemini-flash-lite-latest",
            "gemini-2.5-flash-lite",
            "gemini-flash-latest",
        ]) if m]
        now = time.monotonic()
        ready = [m for m in candidate_models if self._gemini_resting.get(m, 0) <= now]
        candidate_models = ready or candidate_models

        last_err = None
        for model_name in candidate_models:
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    generation_config=genai.GenerationConfig(
                        temperature=0.3,
                        max_output_tokens=8192,
                        response_mime_type="application/json",
                    ),
                )
                # The SDK call is synchronous — run it off the event loop so one
                # slow Gemini request doesn't stall every other API request.
                response = await asyncio.to_thread(model.generate_content, prompt)
                return response.text
            except Exception as e:
                last_err = e
                if "429" in str(e) or "quota" in str(e).lower():
                    self._gemini_resting[model_name] = time.monotonic() + 60
                logger.warning("Gemini model %s failed: %s", model_name, str(e)[:200])

        raise last_err or RuntimeError("All Gemini models failed")

    async def _generate(self, prompt: str) -> str:
        """Route the prompt to the best configured provider, falling back on the rest.

        Only transient failures move to the next provider. A malformed response or
        a bad request stays with the provider that produced it, so a broken prompt
        cannot burn through every key in turn.
        """
        chain = self._provider_chain()
        if not chain:
            raise RuntimeError(
                "No valid AI API key detected. Please configure GEMINI_API_KEY, OPENROUTER_API_KEY, or GROQ_API_KEY in backend/.env"
            )
        last_err: Exception | None = None
        for index, provider in enumerate(chain):
            try:
                return await self._generate_with(provider, prompt)
            except TransientAIError as e:
                last_err = e
                remaining = chain[index + 1:]
                if not remaining:
                    logger.error("Provider %s failed and no standby is configured: %s", provider, e)
                    raise
                logger.warning("Provider %s unavailable (%s) — falling back to %s", provider, e, remaining[0])
        raise last_err or RuntimeError("No AI provider produced a response")

    def _model_override(self, provider: str) -> str:
        """AI_MODEL names a model on one provider only.

        Handing "openai/gpt-oss-20b" to OpenAI after a Groq rate limit is a 400,
        not a fallback, so a standby provider always uses its own default.
        """
        import os
        if provider != self._detect_provider():
            return ""
        return os.getenv("AI_MODEL") or settings.ai_model or ""

    async def _generate_with(self, provider: str, prompt: str) -> str:
        """Route prompt to one named provider."""
        logger.info("Routing AI prompt to provider: %s", provider)
        override = self._model_override(provider)
        keys = self._provider_keys()

        if provider == "openrouter":
            key = keys["openrouter"]
            model = override or "openai/gpt-4o-mini"
            return await self._call_openai_compatible(
                api_url="https://openrouter.ai/api/v1/chat/completions",
                api_key=key,
                model=model,
                prompt=prompt,
                extra_headers={
                    "HTTP-Referer": "http://localhost:5173",
                    "X-Title": "AI Sales Agent Platform",
                },
            )

        elif provider == "groq":
            key = keys["groq"]
            # Groq's free tier limits each model separately (8,000 tokens a minute
            # apiece, measured 24 Sep 2026), so a rate-limited model hands over to
            # the next instead of failing: three models, three budgets.
            models = list(dict.fromkeys([override or GROQ_MODELS[0], *GROQ_MODELS]))
            last_err: Exception | None = None
            for model in models:
                try:
                    return await self._call_openai_compatible(
                        api_url="https://api.groq.com/openai/v1/chat/completions",
                        api_key=key,
                        model=model,
                        prompt=prompt,
                        extra_payload=_groq_payload(model),
                    )
                except TransientAIError as e:
                    last_err = e
                    logger.info("Groq model %s unavailable (%s); trying the next model", model, str(e)[:80])
            raise last_err or TransientAIError("Every Groq model is rate-limited")

        elif provider == "openai":
            key = keys["openai"]
            model = override or "gpt-4o-mini"
            return await self._call_openai_compatible(
                api_url="https://api.openai.com/v1/chat/completions",
                api_key=key,
                model=model,
                prompt=prompt,
            )

        elif provider == "gemini":
            return await self._call_gemini(prompt)

        else:
            raise RuntimeError(
                "No valid AI API key detected. Please configure GEMINI_API_KEY, OPENROUTER_API_KEY, or GROQ_API_KEY in backend/.env"
            )

    def _unwrap_single_object(self, result: dict | list) -> dict:
        """Some models occasionally wrap a single expected object in a 1-item
        list. Unwrap it so callers can rely on getting a dict back."""
        if isinstance(result, list):
            for item in result:
                if isinstance(item, dict):
                    return item
            return {}
        return result

    async def _generate_json(self, prompt: str, retries: int = 2) -> dict | list:
        """Generate a completion and parse it as JSON, retrying on malformed output.

        LLMs occasionally produce syntactically invalid JSON on deeply nested
        schemas (e.g. a misplaced closing brace) — this is non-deterministic, so
        a retry with a fresh generation almost always succeeds.
        """
        last_err: Exception | None = None
        for attempt in range(retries + 1):
            try:
                raw_text = await self._generate(prompt)
                return self._parse_json_response(raw_text)
            except Exception as e:
                last_err = e
                logger.warning("JSON generation attempt %d/%d failed: %s", attempt + 1, retries + 1, e)
                is_last_attempt = attempt == retries
                if not is_last_attempt:
                    # A rate limit needs an actual pause before retrying — an
                    # instant retry just hits the same exhausted token bucket.
                    # Malformed JSON is a generation fluke, not a bucket state,
                    # so it's worth retrying immediately.
                    if "429" in str(e) or "rate_limit" in str(e).lower():
                        await asyncio.sleep(3 * (attempt + 1))
        raise last_err  # type: ignore[misc]

    def is_configured(self) -> bool:
        return self._detect_provider() != "none"

    def load_prompt(self, filename: str) -> str:
        return self._load_prompt(filename)

    async def generate_text(self, prompt: str) -> str:
        """Plain prose, for the few places where JSON would only get in the way.

        Falls through the same provider chain as everything else, so a rate-limited
        primary still produces a result.
        """
        return (await self._generate(prompt)).strip()

    async def generate_json(self, prompt: str) -> dict | list:
        """Public entry point: generate + parse JSON with retry/backoff."""
        return await self._generate_json(prompt)

    async def generate_object(self, prompt: str) -> dict:
        """Like generate_json, but always returns a dict."""
        return self._unwrap_single_object(await self._generate_json(prompt))

    async def generate_approach(
        self,
        prospect_name: str,
        job_title: str,
        company: dict,
        requirement_text: str,
        evidence_snippets: list[str],
        opportunity_fit_total: int,
        company_name: str = "",
        company_description: str = "",
        services: list[dict] | None = None,
        seller_context: str = "",
        observed_signals: str = "",
    ) -> dict:
        """Generate a consultative outreach approach and market intelligence.

        `observed_signals` is what was actually verified from public sources. It is
        handed to the model so its market intelligence agrees with the evidence
        instead of competing with it.
        """
        from datetime import date

        from app.services.persona import approach_context

        template = self._load_prompt("approach_prompt.txt")
        services_str = "; ".join(
            f"{s.get('name', '')}: {s.get('description', '')}" for s in (services or [])
        ) if services else "(not specified)"

        prompt = template.format(
            seller_context=seller_context or approach_context("business"),
            company_name=company_name,
            company_description=company_description,
            services=services_str,
            prospect_name=prospect_name,
            job_title=job_title,
            company_name_lead=company.get("name", "Unknown"),
            industry=company.get("industry", "Unknown"),
            company_size=company.get("company_size", "Unknown"),
            location=company.get("location", "Unknown"),
            requirement_text=requirement_text,
            evidence_snippets=json.dumps(evidence_snippets),
            opportunity_fit_total=opportunity_fit_total,
            observed_signals=observed_signals or "(no public sources were checked)",
            today_date=date.today().isoformat(),
        )

        return self._unwrap_single_object(await self._generate_json(prompt))


# Export singleton
gemini_service = UnifiedLLMService()
