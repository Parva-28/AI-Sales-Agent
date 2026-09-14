# AI Sales Agent

An end-to-end AI sales platform: it **understands a business** from its website and documents, **discovers public requirements** where prospects ask for exactly those services, **enriches and qualifies** them with explainable scores and source links, **calls them with a multilingual AI voice agent**, and **hands interested prospects to the team** with a transcript, summary, next-best action and follow-up email.

Runs on **Web, Android and iOS** (one React codebase, Capacitor native shells) against a multi-tenant FastAPI backend.

---

## The user journey, and where it lives

| # | Journey step | Implementation |
|---|---|---|
| 1 | Register, start a free trial | `POST /auth/register` creates a workspace on a 14-day trial with quotas. Individual and business accounts. JWT auth. |
| 2 | Provide website, details, documents, products | Onboarding: website crawl (same-domain about/services/product pages), PDF/DOCX/TXT/CSV/XLSX upload, free-text description → `POST /business/analyze` |
| 3 | AI researches the business and where customers post | LLM extracts services, value props, ICP, buyer-intent search phrases and call FAQs. Everything is editable. |
| 4 | Subscribe to Lead Generation, AI Calling, or both | `PUT /business/products` plus plans and billing (Stripe Checkout when `STRIPE_SECRET_KEY` is set) |
| 5 | Own calling infrastructure or built-in | Platform Twilio, or the tenant's own Twilio account (verified, Fernet-encrypted) → Settings → Calling |
| 6 | Validate the offering, escalate to an admin if inconclusive | AI suitability verdict: approved / rejected / needs_review. Admin approval queue. AI calling is locked until approved. |
| 7 | Choose industries, locations, keywords or global search | Discover page criteria, source selection, minimum fit |
| 8 | Continuous discovery, enrichment, contacts, original post links | Connectors → keyword pre-filter → LLM qualification (strict no-invention rules) → company-website enrichment with per-field provenance. Scheduled re-scans on Growth and above. |
| 9 | Search, filter, analyze, export, upload own list | Leads workspace with filters, bulk actions, CSV export, CSV/XLSX import with column mapping, dedupe and phone validation, HubSpot contact import, public API for CRMs and forms |
| 10 | Schedule by location/time zone or launch now | Campaigns: start now or at a set time, calling window in each prospect's local time zone, weekdays only |
| 11 | Multilingual calls, FAQs, callbacks, voicemail, retries, transcripts, summaries, next-best actions, handoff | Twilio `<Gather>` speech loop + grounded LLM agent + Sarvam/Twilio TTS in 17 languages. Answering-machine detection → voicemail. Retries until answered. Callbacks at the prospect's requested time. Post-call AI analysis (BANT, interest score, sentiment, next-best action, follow-up email). An interested prospect stops the AI and goes to the team. |
| 12 | Highlight interested prospects, monitor, repeat daily/weekly/monthly | Interested Prospects view plus notifications, analytics and campaign stats, recurring campaigns |

CRM & API integration (Settings → CRM & integrations): HubSpot private-app token → import contacts, and interested prospects are pushed automatically with the call summary as a note. HMAC-signed webhooks (`prospect.interested`, `call.analyzed`, `discovery.completed`) work with Zapier or any CRM. Workspace API keys unlock `POST/GET /api/v1/public/leads`.

Platform features: roles (owner, member, platform admin), notifications, usage metering (leads, voice minutes, AI requests), audit log, rule-based fraud detection (disposable emails, signup velocity, call velocity), Do-Not-Call list, rate limiting, security headers, Twilio webhook signature validation, SSRF-safe fetching, encrypted tenant secrets, and a UI in English, हिन्दी and Español.

**Beyond the brief**
- **Explainable scoring.** Every lead carries a 4-factor fit (intent 35%, ICP 30%, urgency 20%, freshness 15%, with freshness computed from the post date), plus exact-quote evidence and the AI's reasoning.
- **Source transparency by design.** Contact details are kept only when they literally appear in the post or on the company's public site, and every field shows where it came from.
- **Browser test calls.** Talk to the agent (microphone or typed) before it calls anyone. It uses the same agent, FAQs and analysis as real calls.
- **AI follow-up email** drafted from each conversation.
- **Compliance guard.** The agent discloses it is an AI and that the call is recorded, and honours "don't call me" instantly by adding the number to Do-Not-Call.

---

## Architecture

```
React 19 + Vite + Tailwind (web)  ──┐
Capacitor Android / iOS shells   ──┼──►  FastAPI  ──►  PostgreSQL (SQLite locally)
                                   │       │
                                   │       ├─ LLM: OpenRouter / Groq / OpenAI / Gemini (auto-detected)
                                   │       ├─ Speech: Sarvam (STT + natural Indian-language TTS)
                                   │       ├─ Telephony: Twilio (calls, AMD voicemail, recordings, webhooks)
                                   │       ├─ Discovery: EU TED tenders, UK Contracts Finder, Freelancer.com,
                                   │       │   Remotive, Jobicy, Hacker News (keyless); Reddit, LinkedIn/X via
                                   │       │   Tavily search, X API, SAM.gov (keyed); company-domain lookup
                                   │       ├─ CRM: HubSpot (import contacts, push hot prospects), signed webhooks,
                                   │       │   public leads API with workspace API keys
                                   │       └─ APScheduler: campaign engine tick + continuous discovery
Twilio  ──── webhooks (answer / turn / status / recording / inbound) ────►
```

```
backend/app/
  main.py            app, middleware, routers, scheduler lifecycle
  config.py          every environment variable
  db.py              async SQLAlchemy engine (SQLite ↔ Postgres)
  models/db_models.py  tenants, users, business profiles, leads, discovery runs, campaigns,
                     enrolments, calls, notifications, audit logs, usage, fraud flags, DNC
  core/              security (JWT, bcrypt, Fernet), entitlements, fraud, activity, middleware, serializers
  services/          business_analyzer, connectors, discovery, scoring, voice_agent, call_analysis,
                     campaign_engine, telephony, scheduler, languages, timezones, web_fetch, documents
  routers/           auth, business, discovery, leads, campaigns, calls, voice, workspace,
                     notifications, analytics, billing, admin, twilio_webhooks
  prompts/           business analysis, lead extraction, call agent, call analysis, approach
src/
  lib/               api client, auth context, types, i18n, formatting
  components/        ui primitives, shell (layout), shared widgets
  screens/           one file per page
```

---

## Running locally

**Backend**
```bash
cd backend
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # macOS/Linux: .venv/bin/pip
cp .env.example .env    # set at least one AI key; set PLATFORM_ADMIN_EMAILS to your email
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000        # docs at /docs
```

**Frontend**
```bash
npm install
npm run dev             # http://localhost:5173 (API defaults to http://localhost:8000/api/v1)
```

Register with the email listed in `PLATFORM_ADMIN_EMAILS` to get the platform admin console.

### What each key unlocks

| Key | Unlocks |
|---|---|
| `OPENROUTER_API_KEY` / `GROQ_API_KEY` / `GEMINI_API_KEY` | **Required.** Business analysis, lead qualification, the call agent, call analysis |
| `TWILIO_*` + public `PUBLIC_BASE_URL` | Real outbound/inbound phone calls, voicemail, recordings |
| `SARVAM_API_KEY` | Natural Indian-language voices on calls, plus microphone speech recognition in browser test calls |
| `TAVILY_API_KEY` | LinkedIn/X public posts and company/directory web search |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | Reddit communities (Reddit requires OAuth) |
| `X_BEARER_TOKEN` | X/Twitter official recent-search API |
| `SAM_GOV_API_KEY` | US government tenders |
| `STRIPE_SECRET_KEY` | Paid plan checkout (without it, plan changes apply directly) |

### Phone calls locally
Twilio must reach the backend over HTTPS: run `ngrok http 8000` and set `PUBLIC_BASE_URL` to the ngrok URL. On a Twilio trial you can only call verified numbers. For inbound calls, set your Twilio number's voice webhook to `<PUBLIC_BASE_URL>/api/v1/twilio/voice/inbound` and its status callback to `/api/v1/twilio/voice/status`.

---

## Mobile (Android / iOS)

```bash
VITE_API_BASE_URL=https://<your-api-host>/api/v1 npm run build
npx cap sync
npx cap open android     # Android Studio → Run
npx cap open ios         # macOS + Xcode only → Run
```
The API's `CORS_ORIGINS` must include `https://localhost` (Android) and `capacitor://localhost` (iOS). Both are in the defaults.

---

## Deploying

`render.yaml` provisions the API (Docker), a managed Postgres database and the static web app: Render → New → Blueprint. After the first deploy:
- set `PUBLIC_BASE_URL` (API URL), `FRONTEND_URL`, `CORS_ORIGINS` (web URL plus the Capacitor origins) and `VITE_API_BASE_URL` on the web service
- add your AI, Twilio and Sarvam keys

`DEBUG=false` refuses to start with the default JWT secret.

---

## Honest limits
- LinkedIn has no public post-search API and scraping violates its terms. LinkedIn and X posts are found through a web-search API (Tavily) and X's official API only.
- The campaign scheduler and rate limiter run in-process. Run one API instance, or move the scheduler to a worker before scaling out.
- Tables are created with `create_all` (no migrations yet), so schema changes on an existing production database need Alembic.
- Phone speech recognition uses Twilio `<Gather>`, which works turn by turn. Streaming (barge-in) audio via Twilio Media Streams is the next step.
