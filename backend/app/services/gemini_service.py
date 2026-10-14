"""
Unified AI service — supports Google Gemini, OpenRouter, Groq, and OpenAI.
Automatically detects configured API keys and routes requests seamlessly.

Key chaining: each provider may have several keys (GROQ_API_KEYS=k1,k2,…). Requests
take turns across them, and a key or model that is rate-limited, refused or busy rests
while the next answers (services/key_pool.py). Work a person is waiting on as it
happens (`fast=True`: the agent's reply on a live call, Ask KHOJ) goes to the quickest
providers and models first (AI_FAST_PROVIDER_ORDER); everything else to the best
(AI_PROVIDER_ORDER).
"""

import asyncio
import json
import logging
import re
from pathlib import Path
from typing import Optional, List, Dict, Any

import httpx

from app.config import settings, split_keys
from app.services.key_pool import REST_REJECTED, KeyPool, ModelRest, rest_for

logger = logging.getLogger(__name__)

# Resolve prompt template directory
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
GEMINI_API = "https://generativelanguage.googleapis.com/v1beta"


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


PROVIDERS = ("openrouter", "groq", "openai", "gemini")

# Groq's free tier limits each model separately (8,000 tokens a minute apiece, measured
# 24 Sep 2026), so a rate-limited model hands over to the next: three models, three
# budgets, on every key. Best answers first; the fast order puts the quickest first.
GROQ_MODELS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b")
GROQ_FAST_MODELS = ("openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b")

# Gemini models that answered on these keys (measured 14 Oct 2026). gemini-2.5-* is
# closed to new users (404). The newest flash models are often "high demand" (503),
# so a busy one rests briefly and the next is asked; flash-lite answers fastest.
GEMINI_MODELS = ("gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash",
                 "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3.5-flash-lite")
GEMINI_FAST_MODELS = ("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.6-flash")

OPENROUTER_DEFAULT_MODELS = ("openai/gpt-4o-mini",)

# Seconds one attempt may take before the next key, model or provider is asked. Work a
# person is waiting on (fast) moves on sooner.
TIMEOUT = 60.0
FAST_TIMEOUT = 12.0


def _groq_payload(model: str) -> dict | None:
    # gpt-oss models spend completion tokens on hidden reasoning before emitting
    # content; "low" keeps that overhead small so the JSON fits the token budget.
    # Qwen would otherwise print its reasoning ahead of the JSON.
    if "gpt-oss" in model:
        return {"reasoning_effort": "low"}
    if "qwen" in model:
        return {"reasoning_format": "hidden"}
    return None


def _owner(key: str, named: str) -> str:
    """The provider a key belongs to, by its prefix; `named` is the variable it was found in.

    GEMINI_API_KEY is historically overloaded: people paste an OpenRouter, Groq or
    OpenAI key into it. The prefix decides, so a Groq key never ends up in an
    Authorization header sent to OpenAI.
    """
    if key.startswith("sk-or-"):
        return "openrouter"
    if key.startswith("gsk_"):
        return "groq"
    if key.startswith("sk-"):
        return "openai"
    return named


class TransientAIError(RuntimeError):
    """A provider-side failure worth retrying elsewhere: a rate limit, an outage, a timeout or a refused key.

    A malformed response is NOT transient — the same provider will usually get it
    right on a second attempt, so that is handled by the retry in _generate_json.
    `status` is the HTTP status, when there was one.
    """

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


class UnifiedLLMService:
    """Unified LLM service supporting multiple AI providers, several keys each, with automatic fallback."""

    def __init__(self):
        self._pools = {p: KeyPool(p) for p in PROVIDERS}
        self._models_resting = {p: ModelRest() for p in PROVIDERS}

    def _provider_keys(self) -> Dict[str, str]:
        """Each provider's keys, comma-separated ("" if it has none), from every AI key variable.

        Both the single-key variable (GROQ_API_KEY) and the list (GROQ_API_KEYS) are read,
        and either may hold several keys separated by commas.
        """
        import os
        found: Dict[str, List[str]] = {p: [] for p in PROVIDERS}
        for named in PROVIDERS:
            for variable in (f"{named}_api_keys", f"{named}_api_key"):
                raw = os.getenv(variable.upper(), getattr(settings, variable)) or ""
                for key in split_keys(raw):
                    found[_owner(key, named)].append(key)
        return {p: ",".join(dict.fromkeys(keys)) for p, keys in found.items()}

    def _keys(self, provider: str) -> List[str]:
        return split_keys(self._provider_keys().get(provider, ""))

    def _order(self, fast: bool) -> List[str]:
        """AI_PROVIDER_ORDER (or AI_FAST_PROVIDER_ORDER for fast work) as provider names."""
        import os
        quality = os.getenv("AI_PROVIDER_ORDER", settings.ai_provider_order) or ""
        chosen = (os.getenv("AI_FAST_PROVIDER_ORDER", settings.ai_fast_provider_order) or quality) if fast else quality
        return [p for p in (x.strip().lower() for x in chosen.split(",")) if p in PROVIDERS]

    def _detect_provider(self) -> str:
        """The provider asked first for ordinary work, or "none" when no key is configured."""
        import os
        provider = os.getenv("AI_PROVIDER", settings.ai_provider or "auto").lower()
        if provider in PROVIDERS:
            return provider

        keys = self._provider_keys()
        for name in [*self._order(False), *PROVIDERS]:
            if keys[name]:
                return name
        return "none"

    def _provider_chain(self, fast: bool = False) -> List[str]:
        """The configured providers to try, best first.

        Free tiers rate-limit hard and a single 429 used to fail the whole request even
        when another provider's key was sitting in .env unused: every other configured
        provider is a standby. AI_PROVIDER (when not "auto") always goes first; then the
        order set for this kind of work; then the built-in order.
        """
        primary = self._detect_provider()
        if primary == "none":
            return []
        keys = self._provider_keys()
        import os
        explicit = os.getenv("AI_PROVIDER", settings.ai_provider or "auto").lower() in PROVIDERS
        preferred = [primary] if explicit else []
        chain = [*preferred, *self._order(fast), *PROVIDERS]
        return [p for p in dict.fromkeys(chain) if keys[p] or p == primary]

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
        timeout: float = TIMEOUT,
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

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(api_url, headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise TransientAIError(f"AI API unreachable ({type(e).__name__})") from e
        if resp.status_code != 200:
            logger.error("OpenAI-compatible API error %d: %s", resp.status_code, resp.text[:500])
            message = f"AI API Error ({resp.status_code}): {resp.text[:500]}"
            # A refused key or a missing model is no reason to fail the request: the next
            # key, model or provider can answer. Only a bad request (400) is the prompt's fault.
            if resp.status_code in (401, 402, 403, 404, 429) or resp.status_code >= 500:
                raise TransientAIError(message, resp.status_code)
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

    async def _call_gemini(self, api_key: str, model: str, prompt: str, timeout: float = TIMEOUT) -> str:
        """Execute a completion via the Gemini REST API, with this request's own key.

        (The SDK keeps one key for the whole process, which cannot take turns across keys.)
        """
        config: Dict[str, Any] = {"temperature": 0.3, "maxOutputTokens": 8192}
        if "json" in prompt.lower():
            config["responseMimeType"] = "application/json"
        body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": config}
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(f"{GEMINI_API}/models/{model}:generateContent",
                                         headers={"x-goog-api-key": api_key}, json=body)
        except httpx.HTTPError as e:
            raise TransientAIError(f"Gemini unreachable ({type(e).__name__})") from e
        if resp.status_code != 200:
            text = resp.text[:500]
            logger.warning("Gemini %s error %d: %s", model, resp.status_code, text[:200])
            status = resp.status_code
            if status == 400 and "api key" in text.lower():
                status = 403  # Gemini reports a bad key as a 400
            if status in (401, 402, 403, 404, 429) or status >= 500:
                raise TransientAIError(f"Gemini error ({resp.status_code}): {text}", status)
            raise RuntimeError(f"Gemini error ({resp.status_code}): {text}")
        candidates = resp.json().get("candidates") or []
        parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        if not text:
            raise RuntimeError(f"Gemini returned no text (finish reason: {candidates[0].get('finishReason') if candidates else 'blocked'})")
        return text

    async def _try_in_turn(self, provider: str, models: List[str], call) -> str:
        """Ask `models` in order, each on the provider's keys in turn, until one answers.

        A failure rests what failed — the key for that model (rate limit), the whole key
        (refused), or the model for every key (busy for everyone, or gone) — so the
        next request does not walk into it again.
        """
        keys = self._keys(provider)
        if not keys:
            raise TransientAIError(f"No {provider} key is configured")
        pool, models_resting = self._pools[provider], self._models_resting[provider]
        last_err: Exception | None = None
        for model in models_resting.order(list(dict.fromkeys(models))):
            for key in pool.order(keys, model):
                try:
                    return await call(key, model)
                except TransientAIError as e:
                    last_err = e
                    seconds, whole_model = rest_for(e.status, str(e))
                    if whole_model:
                        models_resting.rest(model, seconds)
                        logger.info("%s model %s is unavailable (%s); trying the next model", provider, model, str(e)[:80])
                        break
                    pool.rest(key, seconds, "" if seconds >= REST_REJECTED else model)
                    logger.info("%s key …%s on %s is unavailable (%s); trying the next key",
                                provider, key[-4:], model, str(e)[:80])
        raise last_err or TransientAIError(f"Every {provider} key is unavailable")

    async def _generate(self, prompt: str, fast: bool = False) -> str:
        """Route the prompt to the best configured provider, falling back on the rest.

        Only transient failures move to the next provider. A malformed response or
        a bad request stays with the provider that produced it, so a broken prompt
        cannot burn through every key in turn.
        """
        chain = self._provider_chain(fast)
        if not chain:
            raise RuntimeError(
                "No valid AI API key detected. Please configure GEMINI_API_KEY, OPENROUTER_API_KEY, or GROQ_API_KEY in backend/.env"
            )
        last_err: Exception | None = None
        for index, provider in enumerate(chain):
            try:
                return await self._generate_with(provider, prompt, fast)
            except TransientAIError as e:
                last_err = e
                remaining = chain[index + 1:]
                if not remaining:
                    logger.error("Provider %s failed and no standby is configured: %s", provider, e)
                    raise
                logger.warning("Provider %s unavailable (%s) — falling back to %s", provider, str(e)[:120], remaining[0])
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

    async def _generate_with(self, provider: str, prompt: str, fast: bool = False) -> str:
        """Route prompt to one named provider, trying its models and keys in turn."""
        logger.info("Routing AI prompt to provider: %s%s", provider, " (fast)" if fast else "")
        override = self._model_override(provider)
        timeout = FAST_TIMEOUT if fast else TIMEOUT

        if provider == "openrouter":
            import os
            listed = split_keys(os.getenv("OPENROUTER_MODELS", settings.openrouter_models) or "") or list(OPENROUTER_DEFAULT_MODELS)
            return await self._try_in_turn("openrouter", [m for m in [override, *listed] if m], lambda key, model: self._call_openai_compatible(
                api_url="https://openrouter.ai/api/v1/chat/completions",
                api_key=key,
                model=model,
                prompt=prompt,
                extra_headers={
                    "HTTP-Referer": "http://localhost:5173",
                    "X-Title": "AI Sales Agent Platform",
                },
                timeout=timeout,
            ))

        elif provider == "groq":
            models = [m for m in [override, *(GROQ_FAST_MODELS if fast else GROQ_MODELS)] if m]
            return await self._try_in_turn("groq", models, lambda key, model: self._call_openai_compatible(
                api_url="https://api.groq.com/openai/v1/chat/completions",
                api_key=key,
                model=model,
                prompt=prompt,
                extra_payload=_groq_payload(model),
                timeout=timeout,
            ))

        elif provider == "openai":
            return await self._try_in_turn("openai", [override or "gpt-4o-mini"], lambda key, model: self._call_openai_compatible(
                api_url="https://api.openai.com/v1/chat/completions",
                api_key=key,
                model=model,
                prompt=prompt,
                timeout=timeout,
            ))

        elif provider == "gemini":
            models = [m for m in [override, *(GEMINI_FAST_MODELS if fast else GEMINI_MODELS)] if m]
            return await self._try_in_turn("gemini", models, lambda key, model: self._call_gemini(key, model, prompt, timeout))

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

    async def _generate_json(self, prompt: str, retries: int = 2, fast: bool = False) -> dict | list:
        """Generate a completion and parse it as JSON, retrying on malformed output.

        LLMs occasionally produce syntactically invalid JSON on deeply nested
        schemas (e.g. a misplaced closing brace) — this is non-deterministic, so
        a retry with a fresh generation almost always succeeds.
        """
        last_err: Exception | None = None
        for attempt in range(retries + 1):
            try:
                raw_text = await self._generate(prompt, fast)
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

    async def generate_text(self, prompt: str, fast: bool = False) -> str:
        """Plain prose, for the few places where JSON would only get in the way.

        Falls through the same provider chain as everything else, so a rate-limited
        primary still produces a result. `fast`: someone is waiting on it as it
        happens, so the quickest providers and models go first.
        """
        return (await self._generate(prompt, fast)).strip()

    async def generate_json(self, prompt: str, fast: bool = False) -> dict | list:
        """Public entry point: generate + parse JSON with retry/backoff."""
        return await self._generate_json(prompt, fast=fast)

    async def generate_object(self, prompt: str, fast: bool = False) -> dict:
        """Like generate_json, but always returns a dict."""
        return self._unwrap_single_object(await self._generate_json(prompt, fast=fast))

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
