# AGENTS.md — AI Sales Agent Platform

Context file for AI coding agents (Claude Code, Cursor, etc.) working in this repo. Read this before making changes — it explains what's real, what's simulated, and the conventions that keep the two from getting tangled.

This is a hackathon submission for Futurrizon Technologies' "AI Sales Agent Platform" brief: an end-to-end system that discovers public buying-intent signals, scores and enriches them with explainable AI, qualifies prospects over a real multilingual voice call, and hands a transcript + CRM payload to a human closer. See `README.md` for the human-facing pitch and demo script; this file is the technical map.

## Stack at a glance

- **Frontend**: React 19 + TypeScript, Vite, Tailwind CSS, React Router v6. `npm run dev` (port 5173).
- **Backend**: FastAPI (Python 3.13, venv at `backend/.venv`). `uvicorn app.main:app --reload` from `backend/` (port 8000, docs at `/docs`).
- **AI providers**: Groq (LLM, auto-preferred), Google Gemini (LLM fallback), Sarvam AI (speech-to-text + text-to-speech).
- **Data**: no real database. Frontend demo state lives in `localStorage` via `apiAdapter.ts`; the backend is stateless per-request.

## Repository map

```
src/
  types/index.ts          # every shared TS type — read this first, it's the schema for the whole app
  config/constants.ts     # APP_NAME, DEMO_MODE, API_BASE_URL, VERTICAL_ANCHOR, color tokens
  services/
    apiAdapter.ts          # localStorage-backed "database" — leads, calls, team, billing, tenants, audit log
    authAdapter.ts          # localStorage-backed demo auth/role — separate storage key from apiAdapter on purpose
    aiService.ts            # HTTP client -> backend /discover, /score-lead, /recommend-approach
    voiceService.ts         # HTTP client -> backend /voice/status, /voice/start, /voice/chat
  components/
    ui/                     # Button, Card, Badge, Modal, Drawer, ScoreRing, StatusPill, DemoBadge — the design system
    layout/                 # Sidebar, Header, MainLayout, RequireAuth, RequireRole
    leads/ team/ admin/ analytics/ voice/   # feature-specific components
  pages/                   # one file per route, wired up in App.tsx
  mocks/                   # seedLeads.ts (17 benchmark leads), mockCalls.ts (scripted demo call)

backend/
  app/
    main.py                 # FastAPI app, CORS, router registration, /api/v1/health
    config.py               # Settings (pydantic-settings) — every env var the backend reads
    models/schemas.py       # Pydantic request/response models, mirrors src/types/index.ts
    routers/                # discovery.py, scoring.py, recommendations.py, voice.py — one per endpoint group
    services/
      gemini_service.py     # UnifiedLLMService — provider auto-detection + all LLM calls funnel through here
      voice_service.py      # Sarvam STT/TTS + reuses gemini_service for the voice LLM turn
    prompts/                 # *.txt templates, loaded and .format()-ed by gemini_service
```

## The role & access model

Three roles, picked at sign-in (`src/pages/SignInPage.tsx`), persisted via `authAdapter.ts` under localStorage key `ai_sales_agent_auth_v1` (separate from `apiAdapter.ts`'s `ai_sales_agent_demo_state_v3` key — resetting demo data must not sign the user out, and vice versa).

| Role | Persona (demo) | Extra access |
|---|---|---|
| `individual` | Jordan Blake, Independent Consultant | Baseline: own leads, calls, campaigns |
| `business` | Priya Nandakumar, Futurrizon IT Solutions | + `/team` (Team & Org Management) |
| `admin` | Sam Whitfield, Futurrizon Technologies | + `/admin` (platform-wide tenant oversight) |

Access control is **client-side only** — `RequireAuth.tsx` gates the whole app on `authAdapter.isAuthenticated()`, `RequireRole.tsx` gates specific routes on `authAdapter.getRole()`. There is no server-enforced auth; the FastAPI backend has no concept of users or roles at all. Don't build features that assume otherwise without flagging it — this is a known, deliberate gap (see "Known gaps" below).

`Sidebar.tsx`'s `navItems` array carries an optional `roles: UserRole[]` field; items without it are visible to everyone. Filter logic: `navItems.filter(item => !item.roles || (role && item.roles.includes(role)))`.

## The core workflow, file by file

1. **Onboarding** (`OnboardingPage.tsx`) — 5-step wizard capturing company profile, services, ICP, and voice preferences. Pre-filled from `VERTICAL_ANCHOR` in `constants.ts` (SharePoint/M365 IT consultancy). This context is threaded into every AI prompt downstream via `apiAdapter.getOnboarding()`.

2. **Lead Discovery** (`LeadDiscoveryPage.tsx`) — user pastes/edits requirement text, sets ICP filters, clicks Run. Calls `aiService.runDiscovery()` → backend `POST /discover` (`routers/discovery.py`) → `gemini_service.analyze_requirements()` → LLM extracts leads scored on 4 weighted dimensions (see "Opportunity Fit scoring" below). Falls back to `apiAdapter.getLeads()` (seeded data) if the backend is unreachable or `DEMO_MODE` is on.

3. **Lead Workspace** (`LeadsPage.tsx` + `components/leads/LeadTable.tsx`) — filterable table over `apiAdapter.getLeads()`. `DuplicateWarningBanner.tsx` and `MissingContactFallback.tsx` handle the two "can't fully qualify this lead" edge cases.

4. **Lead Detail** (`LeadDetailPage.tsx`) — full profile, `ScoreDrawer.tsx` for the animated 4-component breakdown, recommended-approach card, market-intelligence sidebar. "Regenerate with Live AI" calls `aiService.scoreLead()` + `aiService.getRecommendation()` for just this lead.

5. **Voice Qualification** (`VoiceCampaignSetupPage.tsx` → `components/voice/VoiceCallSimulator.tsx`) — see the dedicated section below, it's the most involved piece.

6. **Call Outcome** (`CallOutcomePage.tsx`) — transcript, AI summary, sentiment, next-best-action, CRM-ready JSON payload. Reads whatever `apiAdapter.addCallRecord()` was given at the end of a call (live or simulated).

7. **Analytics** (`AnalyticsPage.tsx` + `components/analytics/*`) — funnel, score distribution, source performance, computed from `apiAdapter` state.

8. **Team & Org** (`TeamManagementPage.tsx`, business/admin only) — rep roster, lead assignment, per-rep rollup computed live from `apiAdapter`'s leads+calls+team.

9. **Admin** (`AdminPage.tsx`, admin only) — tenant directory, plan/billing control, audit log, all backed by `apiAdapter`'s `tenants`/`auditLog` arrays.

## The AI integration layer

**Provider routing** (`backend/app/services/gemini_service.py`, `UnifiedLLMService._detect_provider()`): checks `AI_PROVIDER` env var first, then auto-detects from whichever key is set, in this order — OpenRouter → **Groq** → OpenAI → Gemini. Groq is checked ahead of Gemini, so if both keys are set (as they are in this project), Groq wins regardless of which was added first — it's also genuinely faster for these prompts. Default Groq model: `openai/gpt-oss-20b`.

**Reliability patterns baked into `gemini_service.py`** — these exist because testing against a *real* key surfaced real failures; don't remove them:
- `_call_openai_compatible()` sends `max_tokens: 4096` and, for `gpt-oss` models specifically, `reasoning_effort: "low"` (Groq's reasoning models otherwise burn their token budget on hidden reasoning before ever emitting the requested JSON).
- `_generate_json()` wraps generation + JSON parsing with up to 2 retries, with a rate-limit-aware backoff (`asyncio.sleep`) when the failure looks like a 429 — LLMs occasionally emit syntactically invalid JSON on deeply nested schemas, and an immediate retry (non-429 case) or a paced retry (429 case) both reliably recover.
- `_unwrap_single_object()` — some responses come back as a 1-item list instead of a bare object; unwrap before treating as a dict.
- `ensure_str_list()` — coerces a value into a flat list of strings, tolerating a model nesting a list where a string was expected. Used everywhere an LLM-returned array of strings gets parsed (`evidence_snippets`, `suggested_questions`, `likely_objections`, `tech_stack`, `competitor_insight`).
- Routers (`discovery.py`, `scoring.py`, `recommendations.py`) use `raw.get(key) or default`, **never** `raw.get(key, default)`, when parsing LLM output — the LLM often returns an explicit JSON `null` for a field it can't infer, and the two-arg form of `.get()` only applies the default when the key is *absent*, not when it's `null`.

**Opportunity Fit scoring**: backend scores each dimension 0-100 independently (`buying_intent` 35% weight, `icp_match` 30%, `urgency` 20%, `freshness` 15%) and computes `total` as the weighted average — see `backend/app/prompts/scoring_prompt.txt` / `discovery_prompt.txt`. The frontend's seed data and UI (`ScoreDrawer.tsx`, `LeadDetailPage.tsx`) display these as pre-weighted points summing to the total (e.g. "32/35"). `src/services/aiService.ts`'s `normalizeOpportunityFitScale()` converts backend 0-100 scores into that pre-weighted display scale **once, at the API boundary** — do this conversion here, not in the display components, and not in the backend (the backend's 0-100-per-dimension math is correct and used for its own threshold checks like `high_intent = total >= 80`).

**Demo-mode fallback pattern** — used identically by `aiService.isAvailable()` and `voiceService.getStatus()`: if `DEMO_MODE` is true (`VITE_DEMO_MODE !== 'false'`, default true) or the backend health check fails/times out, return "not available" and the calling page falls back to `apiAdapter` seed data with no error shown. Every new AI-touching feature should follow this exact check-then-fallback shape — see `LeadDiscoveryPage.tsx` for the canonical example.

## Voice pipeline specifics

Real-time loop, not a phone/PSTN integration: browser mic → backend → Sarvam/Groq → backend → browser speaker.

- `backend/app/services/voice_service.py` — `speech_to_text()` and `text_to_speech()` call Sarvam directly (`https://api.sarvam.ai/speech-to-text`, `/text-to-speech`, header `api-subscription-key`); `generate_turn()` builds a prompt from `prompts/voice_qualification_prompt.txt` (conversation history flattened to text, not a `messages` array) and reuses `gemini_service._generate_json()` — the voice LLM turn gets the exact same retry/backoff hardening as everything else.
- **Sarvam contract specifics that matter**: TTS request field is `language_code` (not `target_language_code`), model `bulbul:v3` only accepts a specific speaker roster (`shubh`, `priya`, `neha`, `ritu`, `aditya`, etc. — **not** `anushka`, which is `bulbul:v2`-only and will 400). STT accepts browser-native WebM/Opus directly, no transcoding needed. TTS response is `{"audios": ["<base64 WAV>"]}`.
- `backend/app/routers/voice.py` — `GET /voice/status` (configured + missing-keys list), `POST /voice/start` (opening line, no audio in), `POST /voice/chat` (multipart: `audio` file + `lead_context`/`conversation_history` JSON strings + `language`).
- Frontend: `src/services/voiceService.ts` is the HTTP client; `VoiceCallSimulator.tsx` holds **two parallel engines** gated by `engineMode` (`'live' | 'simulated'`, decided once on mount via `voiceService.getStatus()`):
  - **Live**: real `MediaRecorder` capture → `voiceService.sendTurn()` → real audio playback via `playAudio()` (a component-scoped helper that stops any still-playing turn's audio first, so replies never overlap).
  - **Simulated**: the original scripted state machine (`DEMO_SIMULATED_CALL_STEPS` from `mocks/mockCalls.ts`), unchanged in spirit but with a real fixed bug — its step-advancement `useEffect` used to include `seconds` (which ticks every 1s) in its dependency array, cancelling and restarting the 6s step timer every second so it never actually advanced. Now excludes `seconds` deliberately (see the comment at that effect).
  - Both engines share the UI shell (waveform, transcript panel, human-handoff card, timer) and the shared "finish call" handler, which builds an honest `CallRecord` — live-mode calls get `qualification` fields that say "Discussed live — see transcript for specifics" rather than fabricating numbers that were never actually extracted from the conversation.

## Environment & running locally

Backend needs a `.env` in `backend/` (gitignored — copy `backend/.env.example`):
```
GEMINI_API_KEY=...   # https://aistudio.google.com/apikey — fallback provider
GROQ_API_KEY=...     # https://console.groq.com -> API Keys — preferred provider
SARVAM_API_KEY=...   # https://dashboard.sarvam.ai -> API Keys — voice STT/TTS only
```
None of these are required for the app to run — everything degrades gracefully to demo data / simulated voice without them. `GET /api/v1/health` and `GET /api/v1/voice/status` report exactly what's configured.

Frontend needs a `.env` at the repo root (gitignored) **only** if you want live AI instead of the deterministic demo dataset:
```
VITE_DEMO_MODE=false
VITE_AI_API_BASE_URL=http://localhost:8000/api/v1   # optional, this is already the default
```

Run both:
```
# backend, from backend/
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# frontend, from repo root
npm install
npm run dev
```

## Known gaps (don't "fix" these without discussing — they're deliberate scope boundaries)

- **No real database.** All frontend state is `localStorage` via `apiAdapter.ts`. The backend has stubbed `DATABASE_URL`/`JWT_SECRET`/Twilio/HubSpot config fields in `config.py` for a future phase, unused today.
- **Auth is demo-only**, as covered above — no password checks, no server-side session, no real user table.
- **Lead enrichment** (verified emails/phones) is seeded/simulated — no live Clearbit/ZoomInfo-style provider integration.
- **Call Outcome's "Call Recording Playback" widget** is still static decorative UI (a fixed duration/waveform) — real call audio isn't stored or played back after the fact, only during the live call itself.
- `RoadmapPage.tsx` keeps an explicit, honest "Built Now vs. Enterprise Roadmap" list — check it before assuming something is or isn't real.

## Conventions when extending this codebase

- **Design system**: reuse `components/ui/*` (`Button` variants: brand/secondary/outline/ghost/danger/evidence; `Badge` variants: brand/evidence/success/warning/danger/muted/outline; `Card` with `padding`/`elevated` props). Color tokens are Tailwind theme extensions (`bg-canvas`, `text-text-primary`, `border-border-hairline`, `text-evidence`, etc.) plus `num-mono` for tabular numeric display (IBM Plex Mono). Don't invent new ad-hoc colors — match `src/config/constants.ts`'s `COLOR_TOKENS`.
- **New demo data**: extend `apiAdapter.ts`'s `DemoState` interface and bump the `STORAGE_KEY` version suffix (currently `_v3`) rather than trying to migrate old shapes — this is disposable local demo data, a clean reseed is simpler and safer than a migration path.
- **New AI-backed feature**: follow the `aiService.isAvailable()` → live call → fallback pattern exactly (see `LeadDiscoveryPage.tsx`). Never let a missing key or unreachable backend produce a broken UI state — it should always degrade to demo data or a clear inline error banner, never a crash.
- **Testing**: no formal test suite exists yet. Changes were verified this session via `npx tsc -b --noEmit` (frontend), direct `curl` calls against the running backend, and Playwright smoke scripts (temporary, not checked in) driving a real Chromium browser against both dev servers. Follow that pattern for anything AI-pipeline or voice related — a green typecheck alone does not prove an LLM-backed endpoint actually works.
