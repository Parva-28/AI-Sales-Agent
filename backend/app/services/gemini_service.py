"""
Unified AI service — supports Google Gemini, OpenRouter, Groq, and OpenAI.
Automatically detects configured API keys and routes requests seamlessly.
"""

import asyncio
import json
import logging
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


class UnifiedLLMService:
    """Unified LLM service supporting multiple AI providers with automatic fallback."""

    def __init__(self):
        self._gemini_configured = False
        self._gemini_model = None

    def _detect_provider(self) -> str:
        """Detect which AI provider is configured."""
        import os
        provider = os.getenv("AI_PROVIDER", settings.ai_provider or "auto").lower()
        if provider in ["openrouter", "groq", "openai", "gemini"]:
            return provider

        openrouter_key = os.getenv("OPENROUTER_API_KEY", settings.openrouter_api_key)
        gemini_key = os.getenv("GEMINI_API_KEY", settings.gemini_api_key)
        groq_key = os.getenv("GROQ_API_KEY", settings.groq_api_key)
        openai_key = os.getenv("OPENAI_API_KEY", settings.openai_api_key)

        if openrouter_key or (gemini_key and gemini_key.startswith("sk-or-")):
            return "openrouter"
        elif groq_key or (gemini_key and gemini_key.startswith("gsk_")):
            return "groq"
        elif openai_key or (gemini_key and gemini_key.startswith("sk-")):
            return "openai"
        elif gemini_key:
            return "gemini"
        return "none"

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
                raise RuntimeError(f"AI API Error ({resp.status_code}): {resp.text}")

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

        # Try flash models in order of availability
        candidate_models = [
            settings.ai_model,
            "gemini-2.5-flash",
            "gemini-flash-latest",
            "gemini-pro-latest",
            "gemini-1.5-flash",
        ]
        candidate_models = [m for m in candidate_models if m]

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
                response = model.generate_content(prompt)
                return response.text
            except Exception as e:
                last_err = e
                logger.warning("Gemini model %s failed: %s", model_name, e)

        raise last_err or RuntimeError("All Gemini models failed")

    async def _generate(self, prompt: str) -> str:
        """Route prompt to configured provider."""
        provider = self._detect_provider()
        logger.info("Routing AI prompt to provider: %s", provider)

        if provider == "openrouter":
            import os
            key = os.getenv("OPENROUTER_API_KEY") or settings.openrouter_api_key or os.getenv("GEMINI_API_KEY") or settings.gemini_api_key
            model = os.getenv("AI_MODEL") or settings.ai_model or "openai/gpt-4o-mini"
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
            key = settings.groq_api_key or settings.gemini_api_key
            model = settings.ai_model or "openai/gpt-oss-20b"
            return await self._call_openai_compatible(
                api_url="https://api.groq.com/openai/v1/chat/completions",
                api_key=key,
                model=model,
                prompt=prompt,
                # gpt-oss models spend completion tokens on hidden reasoning before
                # emitting content; "low" keeps that overhead small so the JSON
                # response fits comfortably within the token budget.
                extra_payload={"reasoning_effort": "low"} if "gpt-oss" in model else None,
            )

        elif provider == "openai":
            key = settings.openai_api_key or settings.gemini_api_key
            model = settings.ai_model or "gpt-4o-mini"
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

    async def analyze_requirements(
        self,
        company_name: str,
        company_description: str,
        services: list[dict],
        icp: dict,
        requirement_texts: list[str],
        min_opportunity_fit: int = 50,
    ) -> list[dict]:
        """Analyze raw requirement texts and return structured lead intelligence."""
        template = self._load_prompt("discovery_prompt.txt")
        services_str = "; ".join(
            f"{s.get('name', '')}: {s.get('description', '')}" for s in services
        ) if services else "SharePoint Online Implementation, Microsoft 365 Migration, Workflow Automation"

        prompt = template.format(
            company_name=company_name,
            company_description=company_description,
            services=services_str,
            target_industries=", ".join(icp.get("target_industries", [])),
            target_company_sizes=", ".join(icp.get("target_company_sizes", [])),
            target_locations=", ".join(icp.get("target_locations", [])),
            buyer_titles=", ".join(icp.get("buyer_titles", [])),
            keywords=", ".join(icp.get("keywords", [])),
            requirement_texts="\n\n---\n\n".join(
                f"[Requirement {i+1}]:\n{text}"
                for i, text in enumerate(requirement_texts)
            ),
            min_opportunity_fit=min_opportunity_fit,
        )

        leads = await self._generate_json(prompt)

        # Handle object wrapping (e.g. {"leads": [...]})
        if isinstance(leads, dict) and "leads" in leads:
            leads = leads["leads"]
        elif isinstance(leads, dict):
            leads = [leads]

        return leads

    async def score_lead(
        self,
        prospect_name: str,
        job_title: str,
        company: dict,
        requirement_text: str,
        evidence_snippets: list[str],
        source_platform: str,
        icp: dict,
        services: list[dict],
        company_name: str = "Futurrizon IT Solutions",
        company_description: str = "",
    ) -> dict:
        """Score a single lead with explainable, weighted criteria."""
        template = self._load_prompt("scoring_prompt.txt")
        services_str = "; ".join(
            f"{s.get('name', '')}: {s.get('description', '')}" for s in services
        ) if services else "SharePoint Online Implementation, Microsoft 365 Migration"

        prompt = template.format(
            company_name=company_name,
            company_description=company_description,
            services=services_str,
            target_industries=", ".join(icp.get("target_industries", [])),
            target_company_sizes=", ".join(icp.get("target_company_sizes", [])),
            buyer_titles=", ".join(icp.get("buyer_titles", [])),
            keywords=", ".join(icp.get("keywords", [])),
            prospect_name=prospect_name,
            job_title=job_title,
            company_name_lead=company.get("name", "Unknown"),
            industry=company.get("industry", "Unknown"),
            company_size=company.get("company_size", "Unknown"),
            location=company.get("location", "Unknown"),
            requirement_text=requirement_text,
            evidence_snippets=json.dumps(evidence_snippets),
            source_platform=source_platform,
        )

        return self._unwrap_single_object(await self._generate_json(prompt))

    async def generate_approach(
        self,
        prospect_name: str,
        job_title: str,
        company: dict,
        requirement_text: str,
        evidence_snippets: list[str],
        opportunity_fit_total: int,
        company_name: str = "Futurrizon IT Solutions",
        company_description: str = "",
        services: list[dict] | None = None,
    ) -> dict:
        """Generate a consultative outreach approach and market intelligence."""
        from datetime import date

        template = self._load_prompt("approach_prompt.txt")
        services_str = "; ".join(
            f"{s.get('name', '')}: {s.get('description', '')}" for s in (services or [])
        ) if services else "SharePoint Online Implementation, Microsoft 365 Migration"

        prompt = template.format(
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
            today_date=date.today().isoformat(),
        )

        return self._unwrap_single_object(await self._generate_json(prompt))


# Export singleton
gemini_service = UnifiedLLMService()
