# AI Sales Agent

An end-to-end AI sales platform. It **understands a business** from its website and documents, **discovers public requirements** where prospects ask for exactly those services, **enriches and qualifies** them with explainable scores and source links, **calls them with a multilingual AI voice agent**, and **hands interested prospects to the team** with a transcript, summary, next-best action and follow-up email.

One React codebase runs on **Web, Android and iOS** (Capacitor native shells) against a multi-tenant FastAPI backend. Every lead, call and metric in the product is real. There is no seeded data and no simulated flow.

It works for two kinds of seller. **Businesses** get a team workspace that finds B2B prospects for their company. **Individuals** (freelancers and consultants) get the same pipeline tuned to their own skills: it finds freelance projects, contract and remote roles, tenders and requests they can win.

> Built for the Futurrizon Technologies hackathon. Demo submission deadline: **20 September 2026**.

---

## Contents

1. [Project status](#1-project-status)
2. [The user journey, and where it lives](#2-the-user-journey-and-where-it-lives)
3. [Features](#3-features)
4. [Architecture and tech stack](#4-architecture-and-tech-stack)
5. [Repository layout](#5-repository-layout)
6. [Quick start](#6-quick-start)
7. [Configuration reference](#7-configuration-reference)
8. [API keys: what each unlocks and where to get it](#8-api-keys-what-each-unlocks-and-where-to-get-it)
9. [Lead discovery](#9-lead-discovery)
10. [Lead scoring and source transparency](#10-lead-scoring-and-source-transparency)
11. [AI voice calling](#11-ai-voice-calling)
12. [Campaigns](#12-campaigns)
13. [Plans, quotas and entitlements](#13-plans-quotas-and-entitlements)
14. [Roles, notifications and admin](#14-roles-notifications-and-admin)
15. [CRM integration, webhooks and public API](#15-crm-integration-webhooks-and-public-api)
16. [Security and fraud controls](#16-security-and-fraud-controls)
17. [API reference](#17-api-reference)
18. [Data model](#18-data-model)
19. [Frontend](#19-frontend)
20. [Mobile apps (Android / iOS)](#20-mobile-apps-android--ios)
21. [Deployment](#21-deployment)
22. [Testing and verification](#22-testing-and-verification)
23. [Troubleshooting](#23-troubleshooting)
24. [Known limits and roadmap](#24-known-limits-and-roadmap)

---

## 1. Project status

| Area | Status |
|---|---|
| Registration, workspaces, trial, roles | ✅ Working, verified in a browser |
| AI business understanding (website crawl + documents) | ✅ Working. Verified at 90% confidence on the sample brochure |
| Offering validation + admin approval queue | ✅ Working |
| Lead discovery from public sources | ✅ Working with no extra keys. A verified run produced 7 real leads with source links, including an EU tender |
| Individual accounts (freelancers / consultants) | ✅ Working. Verified live: from a three-sentence skills description the AI approved the profile (90% confidence), and one discovery run found 20 opportunities (11 freelance projects, 9 jobs) with a top fit of 84 |
| Explainable scoring and qualification | ✅ Working |
| CSV / XLSX import with mapping, dedupe, validation | ✅ Working (sample: 2 created, 1 duplicate, 1 invalid) |
| Browser test call → transcript → AI analysis | ✅ Working. Correctly classified a prospect as 🔥 hot, with BANT and a follow-up email |
| Interested prospects, notifications, analytics | ✅ Working |
| Campaign engine (windows, retries, voicemail, recurrence) | ✅ Built. Refuses to launch without telephony, as intended |
| HubSpot, signed webhooks, public API | ✅ Built. Webhook delivery and the public API are verified. HubSpot needs checking against a real portal |
| **Real phone calls (Twilio)** | ⚠️ Code complete and signature-validated. **No live call placed yet**: needs a Twilio number and a public URL (ngrok) |
| **Contact enrichment for discovered leads** | ⚠️ Company-website enrichment works. Most public posts publish no phone or email, so discovered leads usually need enrichment before they can be called |
| Indian-language natural voices (Sarvam) | ⚠️ Integrated. Needs `SARVAM_API_KEY` |
| LinkedIn / X / web discovery (Tavily) | ⚠️ Integrated. Needs `TAVILY_API_KEY` |
| Stripe checkout | ⚠️ Integrated. Needs `STRIPE_SECRET_KEY`; without it, plan changes apply directly |
| Android / iOS apps | ⚠️ Capacitor projects generated. Not yet built or run on a device |
| Deployment | ⚠️ Render blueprint written. Not yet deployed |
| Sending follow-up emails | ❌ Drafted by AI, not sent |

---

## 2. The user journey, and where it lives

| # | Journey step | Implementation |
|---|---|---|
| 1 | Register and start a free trial | `POST /auth/register` creates a workspace on a 14-day trial with quotas. Business accounts (team workspace) or individual accounts (freelancer / consultant; brand name optional). JWT auth. |
| 2 | Provide website, details, documents, products | Onboarding: same-domain website crawl (about/services/product pages), document upload (PDF, DOCX, TXT, MD, CSV, XLSX), free-text description → `POST /business/analyze`. Individuals give a portfolio site, a CV or a description of their skills. |
| 3 | AI researches the business and where its customers post | The LLM extracts services, value propositions, ICP, buyer-intent search phrases and call FAQs. Everything is editable. |
| 4 | Subscribe to Lead Generation, AI Calling, or both | `PUT /business/products`, plus plans and billing (Stripe Checkout when configured) |
| 5 | Own calling infrastructure or built-in | Platform Twilio, or the workspace's own Twilio account (verified with Twilio, stored Fernet-encrypted) → Settings → Calling |
| 6 | Validate the offering; escalate to an admin if inconclusive | AI suitability verdict: `approved` / `rejected` / `needs_review`, with an admin approval queue. AI calling stays locked until approved. |
| 7 | Choose industries, locations, keywords or global search | Discover page: criteria, source selection, minimum fit |
| 8 | Continuous discovery, enrichment, contacts, original post links | Connectors → keyword pre-filter → LLM qualification (strict no-invention rules) → company-website enrichment with per-field provenance. Scheduled re-scans on Growth and above. |
| 9 | Search, filter, analyze, export, upload own list | Leads workspace: filters, bulk actions, CSV export, CSV/XLSX import with column mapping, dedupe and phone validation, HubSpot import, public API |
| 10 | Schedule by location and time zone, or launch now | Campaigns: start now or at a set time; calling window in each prospect's local time zone |
| 11 | Multilingual calls, FAQs, callbacks, voicemail, retries, transcripts, summaries, next-best actions, handoff | Twilio `<Gather>` speech loop + grounded LLM agent + Sarvam/Twilio TTS in 17 languages. Answering-machine detection → voicemail. Retries until answered. Callbacks at the prospect's requested time. Post-call AI analysis (BANT, interest score, sentiment, next-best action, follow-up email). An interested prospect stops the AI and goes to the team. |
| 12 | Highlight interested prospects, monitor, repeat daily/weekly/monthly | Interested Prospects view, notifications, analytics, campaign stats, recurring campaigns |

---

## 3. Features

**Business understanding**
- Crawls up to 6 same-domain pages of the company website, plus up to 5 uploaded documents (10 MB each).
- Extracts services, value propositions, ideal customer profile, FAQs and buyer-intent search phrases.
- Scores how suitable the offering is for AI selling and routes unclear cases to a human admin.

**Individual accounts (freelancers and consultants)**
- Onboarding reads a portfolio, CV or skills description instead of a company website.
- The AI writes search phrases the way a client hiring a freelancer would ("need a freelance React developer").
- Qualification treats freelance projects, contract and remote roles, and small tenders as strong opportunities, and rejects needs too large for one person.
- The outreach brief becomes a first-person pitch or proposal, and the call agent says the person will follow up themselves.
- Every discovered opportunity is labelled by type (tender, freelance project, job / contract role, public post), and the Leads list filters by type.
- Screens say Opportunities, Find Opportunities and Interested Clients; the Team tab is hidden.

**Lead generation**
- 11 discovery connectors (6 need no key). See [Lead discovery](#9-lead-discovery).
- Relevance pre-filter, then LLM qualification that may only use facts present in the source.
- Four-factor explainable fit score, exact-quote evidence and AI reasoning on every lead.
- Continuous scheduled discovery on Growth and Enterprise plans.
- Import from CSV/XLSX (up to 5,000 rows) with column mapping, dedupe and phone validation; export to CSV.
- Per-lead actions: rescore, AI "how to approach" brief, company-website enrichment.

**AI calling**
- Outbound and inbound phone calls through Twilio, in 17 languages.
- Browser test calls (microphone or typed) using the same agent, FAQs and analysis as real calls.
- Voicemail detection and messages, recordings, retries, prospect-requested callbacks.
- Post-call analysis: BANT, interest level and score, sentiment, summary, next-best action, follow-up email draft.
- Compliance: the agent says it is an AI and that the call is recorded, and adds the number to Do-Not-Call the moment someone asks.

**Campaigns and follow-up**
- Time-zone-aware calling windows, attempts and retry interval, concurrency limits, recurrence.
- Auto-enrolment of newly discovered leads above a fit threshold.
- Interested prospects are handed to the team, pushed to HubSpot and announced by webhook.

**Platform**
- Multi-tenant workspaces, roles, team invites, notifications, analytics.
- Plans, quotas and usage metering (leads, voice minutes, AI requests, discovery runs).
- Audit log, rule-based fraud detection, Do-Not-Call list, rate limiting, encrypted secrets.
- UI in English, हिन्दी and Español.

---

## 4. Architecture and tech stack

```
React 19 + Vite + Tailwind (web)  ──┐
Capacitor Android / iOS shells   ──┼──►  FastAPI  ──►  PostgreSQL (SQLite locally)
                                   │       │
                                   │       ├─ LLM: OpenRouter / Groq / OpenAI / Gemini (auto-detected)
                                   │       ├─ Speech: Sarvam (STT + natural Indian-language TTS)
                                   │       ├─ Telephony: Twilio (calls, AMD voicemail, recordings, webhooks)
                                   │       ├─ Discovery: EU TED, UK Contracts Finder, Freelancer.com, Remotive,
                                   │       │   Jobicy, Hacker News (keyless); Reddit, LinkedIn/X and web via
                                   │       │   Tavily, X API, SAM.gov (keyed); company-domain lookup
                                   │       ├─ CRM: HubSpot, HMAC-signed webhooks, public leads API
                                   │       └─ APScheduler: campaign engine tick + continuous discovery
Twilio  ──── webhooks (answer / turn / status / recording / inbound) ────►
```

| Layer | Technology |
|---|---|
| Frontend | React 19.2, TypeScript 6.0, Vite 8, Tailwind CSS 3.4, react-router 7, Recharts 3, lucide-react |
| Mobile | Capacitor 7 (Android + iOS shells around the web build) |
| API | FastAPI 0.115, Pydantic 2, Uvicorn |
| Database | SQLAlchemy 2 (async): SQLite via aiosqlite locally, PostgreSQL via asyncpg in production |
| Auth and security | PyJWT (HS256), bcrypt, cryptography (Fernet) |
| AI | OpenRouter, Groq, OpenAI or Google Gemini, selected automatically from whichever key is set |
| Voice | Twilio Programmable Voice; Sarvam AI (`saaras:v3` STT, `bulbul:v3` TTS) |
| Scheduling | APScheduler 3 with `tzdata` for IANA time zones |
| Parsing | BeautifulSoup, pypdf, python-docx, openpyxl |
| Hosting | Docker (Python 3.13-slim), Render blueprint |

---

## 5. Repository layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              app, middleware, routers, scheduler lifecycle, /health
│   │   ├── config.py            every environment variable and its default
│   │   ├── db.py                async engine (SQLite ↔ Postgres URL normalisation)
│   │   ├── models/db_models.py  all tables (see Data model)
│   │   ├── core/                security, entitlements, fraud, activity (audit/notify/usage),
│   │   │                        middleware (rate limits, headers), serializers
│   │   ├── services/            business_analyzer, connectors, discovery, scoring, voice_agent,
│   │   │                        call_analysis, campaign_engine, telephony, scheduler, integrations,
│   │   │                        languages, timezones, phones, web_fetch, documents,
│   │   │                        gemini_service (LLM router), voice_service (Sarvam), audio_cache
│   │   ├── routers/             auth, business, discovery, leads, campaigns, calls, voice, workspace,
│   │   │                        notifications, analytics, billing, admin, integrations, twilio_webhooks
│   │   └── prompts/             business analysis, lead extraction, call agent, call analysis, approach
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── src/
│   ├── lib/                     api client, auth context + route guards, types, i18n, formatting
│   ├── components/ui/           Badge, Button, Card, Common, Drawer, Field, Modal, ScoreRing
│   ├── components/shell/        AppLayout (sidebar, notifications, banners, mobile drawer)
│   ├── components/shared/       AddToCampaignModal, LanguageSelect, ProfileEditor, ValidationCard
│   ├── screens/                 one file per page (see Frontend)
│   └── App.tsx                  routes, all screens lazy-loaded
├── android/  ios/               Capacitor native projects
├── docs/SETUP.md                step-by-step setup guide with direct links
├── samples/                     sample company brochure and sample lead CSV
├── scripts/set-key.ps1          safe .env key editor (Windows)
├── capacitor.config.ts
├── render.yaml                  Render blueprint: API + Postgres + static web
└── AGENTS.md                    conventions for contributors and AI coding agents
```

---

## 6. Quick start

For a click-by-click walkthrough with direct links, see **[docs/SETUP.md](docs/SETUP.md)**.

### Prerequisites
- Node.js 18+ — https://nodejs.org/en/download
- Python 3.11+ (3.13 is used in Docker) — https://www.python.org/downloads/
- Git — https://git-scm.com/downloads
- An AI key (OpenRouter is the easiest: https://openrouter.ai/keys)

### Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt        # macOS/Linux: .venv/bin/pip
cp .env.example .env
```

Set at least `JWT_SECRET`, `PLATFORM_ADMIN_EMAILS` and one AI key in `backend/.env`, then:

```bash
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

- Health check: http://localhost:8000/api/v1/health
- Interactive API docs: http://localhost:8000/docs

### Frontend

From the project root, in a second terminal:

```bash
npm install
npm run dev          # http://localhost:5173
```

The web app calls `http://localhost:8000/api/v1` unless `VITE_API_BASE_URL` is set.

### Adding keys safely (Windows)

Keys belong only in `backend/.env`, which git ignores. Never paste them into chats or commit them.

```bash
powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 TAVILY_API_KEY tvly-xxxxx
powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 -List     # shows set/empty, masks secrets
```

Restart the backend after changing keys.

### First run
1. Register at http://localhost:5173/register. Use an email listed in `PLATFORM_ADMIN_EMAILS` to also get the admin console.
2. Onboarding: give a website, a description or documents. A ready-made sample is [samples/Cloudwise-M365-Services-Brochure.docx](samples/Cloudwise-M365-Services-Brochure.docx).
3. Review what the AI understood. Correct anything wrong, especially the FAQs: the voice agent may only state facts from them.
4. Choose products: Lead Generation, AI Calling, or both.
5. **Discover** → Run discovery (about a minute). Every lead links to its original public post.
6. **Leads → Import** using [samples/sample-leads.csv](samples/sample-leads.csv). It contains 3 valid rows and 2 deliberately invalid ones to show validation.
7. Open a lead → **Test call in browser**. Speak (Chrome) or type, then **End** to see the transcript, qualification, interest score and follow-up email.
8. If the offering shows "needs review", sign in as the platform admin → **Platform Admin → Approvals** → approve. AI calling unlocks.

---

## 7. Configuration reference

All variables are read by `backend/app/config.py` and listed in `backend/.env.example`. Names are case-insensitive.

**Server**

| Variable | Default | Purpose |
|---|---|---|
| `DEBUG` | `false` | Verbose logging; accepts unsigned Twilio webhooks. With `false`, the default JWT secret is refused |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Bind address |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | Public HTTPS URL of the API. Twilio webhooks and TTS audio URLs are built from it |
| `FRONTEND_URL` | `http://localhost:5173` | Used for Stripe checkout return URLs |
| `CORS_ORIGINS` | web + `capacitor://localhost` + `https://localhost` | Comma-separated allowed origins. Keep both Capacitor origins for the mobile apps |

**Database and security**

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./ai_sales_agent.db` | `postgres://` and `postgresql://` URLs are converted to asyncpg automatically |
| `JWT_SECRET` | insecure dev value | **Required in production.** Signs sessions |
| `JWT_EXPIRY_HOURS` | `72` | Session lifetime |
| `ENCRYPTION_KEY` | derived from `JWT_SECRET` | Fernet key for tenant secrets (Twilio, HubSpot, webhook secret) |
| `TRIAL_DAYS` | `14` | Free-trial length |
| `PLATFORM_ADMIN_EMAILS` | empty | Comma-separated emails that become platform admins at registration |

**AI and voice**

| Variable | Default | Purpose |
|---|---|---|
| `OPENROUTER_API_KEY` / `GROQ_API_KEY` / `GEMINI_API_KEY` / `OPENAI_API_KEY` | empty | At least one is required |
| `AI_PROVIDER` | `auto` | `auto`, `openrouter`, `groq`, `gemini` or `openai` |
| `AI_MODEL` | provider default | Model override, e.g. `openai/gpt-4o-mini` |
| `SARVAM_API_KEY` | empty | Natural Indian-language TTS and speech recognition |
| `SARVAM_STT_MODEL` / `SARVAM_TTS_MODEL` / `SARVAM_TTS_SPEAKER` | `saaras:v3` / `bulbul:v3` / `priya` | Sarvam model and voice |

**Telephony, discovery, billing, engine**

| Variable | Default | Purpose |
|---|---|---|
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_PHONE_NUMBER` | empty | Platform calling. All three are needed |
| `TAVILY_API_KEY` | empty | LinkedIn/X posts and web search sources |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | empty | Reddit source (OAuth) |
| `X_BEARER_TOKEN` | empty | X official recent-search API |
| `SAM_GOV_API_KEY` | empty | US government tenders |
| `DISCOVERY_INTERVAL_HOURS` | `6` | Continuous discovery interval |
| `STRIPE_SECRET_KEY` | empty | Stripe Checkout. Without it, plan changes apply directly |
| `BILLING_CURRENCY` | `usd` | Checkout currency |
| `RUN_SCHEDULER` | `true` | Campaign engine and continuous discovery. Set `false` in tests |
| `CAMPAIGN_TICK_SECONDS` | `30` | How often the campaign engine runs |
| `MAX_CONCURRENT_CALLS_PER_TENANT` | `3` | Simultaneous calls per workspace |

**Frontend**

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | API base URL, baked in at build time. Required for mobile and deployed builds |

---

## 8. API keys: what each unlocks and where to get it

| Key | Unlocks | Where to get it | Free tier |
|---|---|---|---|
| OpenRouter / Groq / Gemini / OpenAI | **Required.** Business analysis, qualification, the call agent, call analysis | https://openrouter.ai/keys · https://console.groq.com/keys | Yes |
| Twilio SID, token, number | Real outbound and inbound calls, voicemail, recordings | https://www.twilio.com/try-twilio | Trial credit; verified numbers only |
| `PUBLIC_BASE_URL` via ngrok | Lets Twilio reach a local backend | https://dashboard.ngrok.com/signup | Yes |
| Sarvam | Natural Indian-language voices; microphone transcription in browser test calls | https://dashboard.sarvam.ai | Yes |
| Tavily | LinkedIn and X public posts, company and directory web search | https://app.tavily.com | Yes |
| Reddit | Reddit communities | https://www.reddit.com/prefs/apps (app type **script**) | Yes |
| SAM.gov | US government tenders | https://sam.gov → Account Details → API key | Yes |
| X bearer token | X official recent search | https://developer.x.com | Search needs a paid tier |
| Stripe | Paid plan checkout | https://dashboard.stripe.com/test/apikeys | Test mode |
| HubSpot private-app token | CRM import and push. **Entered in the app** (Settings → CRM & integrations), not in `.env` | https://app.hubspot.com → Settings → Integrations → Private Apps (scopes `crm.objects.contacts.read`, `crm.objects.contacts.write`) | Free CRM |

`GET /api/v1/health` reports `ai_configured`, `speech_configured` and `telephony_configured`.

---

## 9. Lead discovery

A discovery run builds search queries from the business profile, queries each selected source, drops posts that don't mention the relevant terms (word-boundary match, with a stoplist of generic words), has the LLM qualify the rest, then scores, deduplicates and stores the leads.

| Source | Category | Key needed | Query style |
|---|---|---|---|
| EU public tenders (TED) | Government tenders | — | keyword |
| UK Contracts Finder | Government tenders | — | keyword |
| Freelancer.com projects | Freelance platforms | — | keyword |
| Remotive | Job boards | — | keyword |
| Jobicy | Job boards | — | keyword |
| Hacker News | Tech communities | — | keyword |
| Reddit | Communities and forums | `REDDIT_CLIENT_ID` | keyword |
| LinkedIn and X public posts (via web search) | Social | `TAVILY_API_KEY` | phrase |
| Company websites and public directories | Web | `TAVILY_API_KEY` | phrase |
| X / Twitter official API | Social | `X_BEARER_TOKEN` | keyword |
| SAM.gov | Government tenders | `SAM_GOV_API_KEY` | keyword |

**Keyword** sources receive short service terms. **Phrase** sources receive buyer-intent sentences, because web search handles natural language well. Sources whose key is missing are shown as unavailable rather than hidden in the source picker. `GET /discovery/sources` returns the list with availability.

Runs execute in the background; poll `GET /discovery/runs/{id}`. Completed runs raise a `discovery.completed` notification and webhook. On Growth and Enterprise, continuous discovery re-runs every `DISCOVERY_INTERVAL_HOURS`.

---

## 10. Lead scoring and source transparency

**Fit score** — the LLM rates three dimensions from 0 to 100; freshness is computed from the post date; the weighted total is computed in code so it always matches its parts.

| Factor | Weight | Source |
|---|---|---|
| Intent | 35% | LLM, with quoted evidence |
| ICP match | 30% | LLM, against the business profile |
| Urgency | 20% | LLM |
| Freshness | 15% | Post age: ≤2 days 100 · ≤7 85 · ≤14 70 · ≤30 50 · ≤60 30 · older 15 · unknown 50 |

Fit labels: **Excellent** ≥ 85 · **Strong** ≥ 70 · **Moderate** ≥ 50 · **Weak** below 50.

**Source transparency** — contact details are stored only when they literally appear in the source post or on the company's public website. Each lead records its `source_platform`, `source_url`, `source_posted_at`, and a `field_sources` map saying where every field came from: `source_post`, `company_website:<url>`, `csv_import` or `user`.

Lead origins: `discovered`, `imported`, `manual`, `crm`.
Lead statuses: `new`, `reviewed`, `in_campaign`, `contacted`, `callback`, `interested`, `not_interested`, `handed_off`, `do_not_call`.

**Opportunity type** — every discovered lead is labelled from the source it came from: `tender` (TED, UK Contracts Finder, SAM.gov), `project` (Freelancer.com), `job` (Remotive, Jobicy) or `post` (Hacker News, Reddit, LinkedIn, X, web). It appears as `opportunityType` in the API, as a badge in the app, and as the `oppType` filter on `GET /leads` and `GET /leads/export.csv`. Imported and manual leads have no type.

---

## 11. AI voice calling

### Languages

| Code | Language | Natural voice (Sarvam) |
|---|---|---|
| `en` | English | — |
| `en-IN` | English (India) | ✅ |
| `en-GB` | English (UK) | — |
| `hi` | Hindi | ✅ |
| `bn` | Bengali | ✅ |
| `ta` | Tamil | ✅ |
| `te` | Telugu | ✅ |
| `kn` | Kannada | ✅ |
| `ml` | Malayalam | ✅ |
| `mr` | Marathi | ✅ |
| `gu` | Gujarati | ✅ |
| `pa` | Punjabi | ✅ |
| `es` | Spanish | — |
| `fr` | French | — |
| `de` | German | — |
| `pt` | Portuguese (Brazil) | — |
| `ar` | Arabic | — |

Languages without a Sarvam voice use Twilio `<Say>` (Amazon Polly / Google voices). Indian-language agents code-switch to English for technical terms, as a bilingual professional would.

### How a phone call works
1. The campaign engine (or **Call now**) creates a call and dials through Twilio with recording on, a 25-second ring timeout and answering-machine detection (10-second timeout).
2. `POST /twilio/voice/answer` — a person answered: the agent greets, discloses that it is an AI and that the call is recorded, and asks the first question. A machine answered: the voicemail message plays.
3. `POST /twilio/voice/turn` — each utterance arrives from `<Gather>` speech recognition; the agent answers from the business profile and FAQs only, and decides the intent: `continue`, `interested`, `callback`, `not_interested`, `do_not_call`, `handoff` or `end`.
4. `POST /twilio/voice/status` and `/recording` — final status, duration and recording are stored; retries or callbacks are scheduled.
5. Post-call AI analysis produces BANT, interest level (`hot`, `warm`, `cold`, `not_interested`) and score, sentiment, summary, next-best action and a follow-up email.
6. An interested prospect is marked `handed_off`: the AI stops calling them, the team is notified, HubSpot and webhooks are updated. A later call can't downgrade them.

Call statuses: `queued`, `ringing`, `in_progress`, `completed`, `no_answer`, `busy`, `failed`, `voicemail`, `canceled`.

**Inbound calls** — point the Twilio number's voice webhook at `<PUBLIC_BASE_URL>/api/v1/twilio/voice/inbound` and its status callback at `/api/v1/twilio/voice/status` (HTTP POST).

**Browser test calls** — `POST /voice/sessions` starts a call on the `web` channel. It uses the same agent and analysis, with no phone or Twilio needed.

**Own telephony** — on Growth and above, a workspace can use its own Twilio account (Settings → Calling). Credentials are checked against Twilio and stored encrypted.

---

## 12. Campaigns

| Setting | Default | Notes |
|---|---|---|
| Mode | `calling_only` | or `leads_and_calling`, which auto-enrols newly discovered leads |
| Auto-enrol minimum fit | 75 | For `leads_and_calling` |
| Language / agent name | `en` / Maya | Any of the 17 languages |
| Objective and qualifying questions | — | Steer the conversation |
| Start | now | or a scheduled time |
| Calling window | 09:00–18:00 | In each prospect's local time zone, or a default zone |
| Max attempts | 3 | Per prospect |
| Retry interval | 120 minutes | After no-answer, busy, failed or voicemail |
| Voicemail | on | With a custom message |
| Recurrence | none | `daily`, `weekly` or `monthly` |

Campaign statuses: `draft`, `scheduled`, `running`, `paused`, `completed`.

The engine runs every `CAMPAIGN_TICK_SECONDS`. On each tick it skips Do-Not-Call numbers, leads without a phone and leads already interested or opted out; respects the concurrency limit, voice-minute quota and fraud limits; honours callbacks at the agreed time even outside the window; marks prospects `unreachable` after the last attempt; and completes the campaign with a summary notification when everyone is reached or exhausted.

A campaign will not launch without working telephony and an approved offering.

---

## 13. Plans, quotas and entitlements

| Plan | Price / month | Leads / month | Voice minutes | Seats | Continuous discovery | Own Twilio |
|---|---|---|---|---|---|---|
| Free Trial | $0 (14 days) | 100 | 30 | 1 | — | — |
| Starter | $49 | 500 | 150 | 2 | — | — |
| Growth | $199 | 2,500 | 800 | 10 | ✅ | ✅ |
| Enterprise | $799 | 15,000 | 5,000 | 50 | ✅ | ✅ |

- Usage is metered monthly: leads created, voice seconds, AI requests, discovery runs (`GET /billing/subscription`).
- Expired trial → HTTP **402** until a plan is chosen. Suspended workspace or a product not subscribed → HTTP **403**.
- Only the workspace owner can change plans. With Stripe configured, `POST /billing/change-plan` returns a Checkout URL and `POST /billing/confirm` applies the plan after payment.

---

## 14. Roles, notifications and admin

**Roles**
- `owner` — full control of the workspace: billing, team, telephony, integrations.
- `member` — works leads, campaigns and calls.
- `platform_admin` — everything above plus the Platform Admin console. Granted to emails in `PLATFORM_ADMIN_EMAILS`.

Individual accounts are single-person workspaces, so the Team tab is hidden.

**Notifications** (bell in the app, polled every 30 seconds): `validation.approved`, `validation.rejected`, `validation.pending`, `admin.review_required`, `discovery.completed`, `prospect.hot`, `call.callback`, `campaign.started`, `campaign.paused`, `campaign.completed`, `quota.leads`, `billing.upgraded`, `account.status`.

**Platform Admin console** — platform overview; workspace list where an admin can change plan, suspend or reactivate, adjust lead and voice-minute quotas, and extend trials; offering-approval queue; audit log; fraud flags with resolve.

---

## 15. CRM integration, webhooks and public API

Configured under **Settings → CRM & integrations** (owner only).

### HubSpot
Paste a private-app token. Then **Import contacts** pulls HubSpot contacts in as leads. Every prospect who turns interested is pushed back automatically, with the AI call summary attached as a note. Individual leads can also be pushed manually.

### Signed webhooks
Set an HTTPS URL; private and internal addresses are rejected. Events:

| Event | When |
|---|---|
| `prospect.interested` | A prospect is handed to the team |
| `call.analyzed` | Post-call analysis finished |
| `discovery.completed` | A discovery run finished |

Each delivery is a `POST` with JSON `{"event", "occurredAt", "workspaceId", "data"}` and two headers:
- `X-ASA-Event: <event>`
- `X-ASA-Signature: sha256=<HMAC-SHA256 of the raw body, keyed with your webhook secret>`

Verify it like this:

```python
import hashlib, hmac

def verify(secret: str, raw_body: bytes, header: str) -> bool:
    expected = "sha256=" + hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header)
```

**Send test event** delivers a sample so you can check the receiver. Works with Zapier, Make or any CRM.

### Public leads API
Generate a workspace API key (it is shown once; only a hash and a short prefix are stored). Send it in the `X-API-Key` header.

```bash
# Create leads (deduplicated)
curl -X POST https://<api-host>/api/v1/public/leads \
  -H "X-API-Key: <key>" -H "Content-Type: application/json" \
  -d '[{"name":"Jane Doe","company":"Acme","phone":"+15551234567","email":"jane@acme.com"}]'

# List leads, optionally by status
curl "https://<api-host>/api/v1/public/leads?status=interested" -H "X-API-Key: <key>"
```

A missing or wrong key returns **401**. The public API allows 60 requests per minute.

---

## 16. Security and fraud controls

**Security**
- Passwords hashed with bcrypt; sessions are HS256 JWTs (72 hours by default).
- Tenant secrets — Twilio credentials, HubSpot token, webhook secret — are Fernet-encrypted at rest. API keys are stored only as hashes.
- Strict tenant isolation: every query filters by workspace, and cross-workspace access returns 404.
- Twilio webhooks require a valid `X-Twilio-Signature` (unsigned requests are accepted only with `DEBUG=true`).
- SSRF protection on every server-side fetch: private, loopback, link-local, reserved and multicast addresses are refused; responses are capped at 2 MB with a 15-second timeout.
- Security headers on every response (including `X-Frame-Options: DENY` and `Referrer-Policy: strict-origin-when-cross-origin`).
- Unhandled errors return a generic message; internals and provider responses are never exposed.
- Upload limits: 5 documents × 10 MB; 5,000 rows per import.
- Audit log of sensitive actions: sign-ins (including failed ones), registration, password changes, business and product changes, plan changes, team changes, telephony and integration changes, API key rotation, lead imports, exports, bulk edits and deletions, calls placed, prospect handoffs, and admin actions.
- The API refuses to start in production with the default JWT secret.

**Rate limits** (per client IP, per minute; first matching rule wins)

| Endpoint | Limit |
|---|---|
| `POST /auth/login` | 10 |
| `POST /auth/register` | 5 |
| `POST /business/analyze` | 6 |
| `POST /discovery/run` | 6 |
| `POST /calls/dial` | 20 |
| `/voice/*` (browser test calls) | 60 |
| `/public/*` | 60 |
| `/twilio/*` (webhooks) | 600 |
| everything else under `/api/v1/` | 600 |

**Fraud detection** (flags go to the admin console)
- Disposable email domains at signup (15-domain blocklist) — blocked.
- More than 3 signups from one IP in 24 hours — blocked.
- More than 120 calls from one workspace in an hour — calling paused and flagged.

**Compliance**
- Do-Not-Call list per workspace (Settings → Do-Not-Call); numbers are also added automatically when a prospect asks.
- The agent discloses that it is an AI and that the call is recorded.

---

## 17. API reference

All routes are under `/api/v1`. Interactive documentation is at `/docs`. Routes need `Authorization: Bearer <token>` except auth, health, Twilio webhooks (signature-checked) and the public API (`X-API-Key`).

| Group | Routes |
|---|---|
| System | `GET /health` |
| Auth | `POST /auth/register` · `POST /auth/login` · `GET /auth/me` |
| Business | `GET /business/profile` · `POST /business/analyze` · `PUT /business/profile` · `POST /business/request-review` · `PUT /business/products` |
| Discovery | `GET /discovery/sources` · `POST /discovery/run` · `GET /discovery/runs` · `GET /discovery/runs/{id}` |
| Leads | `GET /leads` (filters `q`, `status`, `origin`, `source`, `oppType`, `minFit`, `hot`, `hasPhone`, `runId`, `sort`) · `POST /leads` · `GET /leads/export.csv` · `POST /leads/import/preview` · `POST /leads/import` · `GET/PATCH/DELETE /leads/{id}` · `POST /leads/bulk` · `POST /leads/{id}/rescore` · `POST /leads/{id}/approach` · `POST /leads/{id}/enrich` |
| Campaigns | `GET /campaigns` · `POST /campaigns` · `GET/PATCH/DELETE /campaigns/{id}` · `POST /campaigns/{id}/leads` · `DELETE /campaigns/{id}/leads/{lead_id}` · `POST /campaigns/{id}/launch` · `/pause` · `/resume` · `/repeat` |
| Calls | `GET /calls/languages` · `GET /calls` · `GET /calls/{id}` · `GET /calls/{id}/recording` · `POST /calls/{id}/analyze` · `POST /calls/dial` |
| Browser calls | `GET /voice/status` · `POST /voice/sessions` · `POST /voice/sessions/{id}/turn` · `POST /voice/sessions/{id}/end` |
| Workspace | `GET/PUT /workspace/telephony` · `GET/POST /workspace/members` · `DELETE /workspace/members/{id}` · `GET/POST /workspace/dnc` · `DELETE /workspace/dnc/{id}` · `PATCH /workspace/me` |
| Notifications | `GET /notifications` · `POST /notifications/{id}/read` · `POST /notifications/read-all` |
| Analytics | `GET /analytics/overview` |
| Billing | `GET /billing/plans` · `GET /billing/subscription` · `POST /billing/change-plan` · `POST /billing/confirm` |
| Integrations | `GET /integrations` · `PUT /integrations/webhook` · `POST /integrations/webhook/test` · `PUT/DELETE /integrations/hubspot` · `POST /integrations/hubspot/import` · `POST /integrations/hubspot/push/{lead_id}` · `POST /integrations/api-key` |
| Public API | `POST /public/leads` · `GET /public/leads` |
| Admin | `GET /admin/overview` · `GET /admin/tenants` · `PATCH /admin/tenants/{id}` · `GET /admin/approvals` · `POST /admin/approvals/{tenant_id}` · `GET /admin/audit` · `GET /admin/fraud` · `POST /admin/fraud/{id}/resolve` |
| Twilio webhooks | `GET /twilio/audio/{id}` · `POST /twilio/voice/answer` · `/turn` · `/status` · `/recording` · `/inbound` |

---

## 18. Data model

| Table | Holds |
|---|---|
| `tenants` | Workspace, account type, plan, trial end, products, quotas, telephony mode and encrypted credentials, integration settings |
| `users` | Email, bcrypt hash, role, language, last login, signup IP |
| `business_profiles` | Company details, services, value propositions, ICP, FAQs, search phrases, source documents, validation verdict |
| `discovery_runs` | Criteria, sources, progress, counts, errors |
| `leads` | Contact and company fields, origin, source provenance, four-factor scores, evidence, status, interest score |
| `campaigns` | Settings listed in [Campaigns](#12-campaigns) |
| `campaign_leads` | Enrolment: status, attempts, next attempt, callback time, outcome, skip reason |
| `calls` | Direction, channel, status, transcript, recording, duration, agent outcome, AI analysis |
| `notifications` | In-app notifications per workspace |
| `audit_logs` | Who did what, when, from where |
| `usage_records` | Metered usage for quotas and billing |
| `fraud_flags` | Rule, severity, detail, resolution |
| `do_not_call` | Per-workspace blocked numbers |

All timestamps are timezone-aware UTC, including on SQLite. Tables are created on startup with `create_all`; there are no migrations yet.

---

## 19. Frontend

| Route | Screen |
|---|---|
| `/login`, `/register` | Sign in, create a workspace |
| `/onboarding` | Describe the business, review what the AI understood, choose products |
| `/dashboard` | Setup checklist; KPIs (leads in 30 days, AI calls, conversations, interested, callbacks, voice minutes); 30-day activity; recent discovery runs; top sources |
| `/discover` | Discovery criteria, sources, runs |
| `/leads`, `/leads/:id`, `/leads/import` | Lead workspace, lead detail with score breakdown, CSV/XLSX import |
| `/campaigns`, `/campaigns/new`, `/campaigns/:id` | Campaign list, builder, live progress |
| `/calls`, `/calls/:id` | Call log, transcript, recording and AI analysis |
| `/test-call` | Browser test call with the AI agent |
| `/prospects` | Interested prospects ready for the team |
| `/analytics` | KPIs (leads, high intent, average fit, calls, connect rate, conversations, interested, average talk time); conversion funnel; daily activity; source performance; fit distribution; call outcomes; prospect interest; sentiment |
| `/plans` | Plans and usage |
| `/settings` | Tabs: Business profile · Calling · CRM & integrations · Team · Do-Not-Call · Account |
| `/admin` | Platform Admin console (platform admins only) |

Every screen is lazy-loaded (initial bundle about 79 KB gzipped) and works at phone width. The interface is available in English, Hindi and Spanish. For individual accounts the wording adapts: Leads become Opportunities, Discover becomes Find Opportunities, Interested Prospects become Interested Clients, and onboarding and the profile editor ask about skills and clients instead of a company.

Scripts: `npm run dev` · `npm run build` (typecheck + production build) · `npm run preview` · `npm run lint` (oxlint).

---

## 20. Mobile apps (Android / iOS)

The apps are the same React app inside Capacitor shells, so they always match the web UI.

- App ID `com.aisalesagent.app`, name "AI Sales Agent", Android scheme `https`.
- Android permissions: `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS`. iOS: microphone and speech-recognition usage descriptions (for browser test calls).

```bash
# Point the app at a backend a phone can reach (ngrok or deployed URL; localhost won't work)
VITE_API_BASE_URL=https://<api-host>/api/v1 npm run build
npx cap sync
npx cap open android     # Android Studio → Run
npx cap open ios         # macOS + Xcode only → Run
```

The API's `CORS_ORIGINS` must include `https://localhost` (Android) and `capacitor://localhost` (iOS).

---

## 21. Deployment

`render.yaml` provisions three things on Render (**New → Blueprint** → select the repo):
- **ai-sales-agent-api** — the backend as a Docker service, health-checked at `/api/v1/health`, with a generated `JWT_SECRET` and `DEBUG=false`.
- **ai-sales-agent-db** — managed PostgreSQL, wired to `DATABASE_URL`.
- **ai-sales-agent-web** — the static web app with SPA rewrites.

After the first deploy:
1. On the API, set `PUBLIC_BASE_URL` (its own URL), `FRONTEND_URL`, `CORS_ORIGINS` (web URL plus `https://localhost` and `capacitor://localhost`), `PLATFORM_ADMIN_EMAILS` and your keys.
2. On the web service, set `VITE_API_BASE_URL` to `<api-url>/api/v1` and redeploy.
3. Point the Twilio webhooks at the deployed URL. ngrok is then unnecessary.

Run a **single** API instance: the campaign scheduler and rate limiter live in-process (the Dockerfile starts one Uvicorn worker).

---

## 22. Testing and verification

```bash
# Frontend
npx tsc -b --noEmit
npx vite build

# Backend imports and route registration
cd backend && .venv/Scripts/python -c "import app.main"
```

Backend flows are exercised in-process with `httpx.ASGITransport`, using a scratch SQLite `DATABASE_URL` and `RUN_SCHEDULER=false`. A passing typecheck doesn't prove an LLM-backed flow works; run those against a real key.

Verified end to end in a real browser: registration → business analysis (approved, 90% confidence) → live discovery (7 real leads with source links) → CSV import (2 created, 1 duplicate, 1 invalid) → browser test call classified hot, with BANT and a follow-up email → campaign correctly excluding the interested prospect and refusing to launch without telephony → analytics, prospects and admin views → mobile layout at 390 px. Integrations: webhook rejects `http` and private addresses and delivered a signed test event; a bad HubSpot token is rejected; the public API creates, deduplicates and lists leads. Individual accounts: a freelancer registered without a brand name was analyzed from a skills description (approved, 90%); one discovery run returned 20 typed opportunities; the `oppType` filter returned only matching types; and the outreach approach came back as a first-person pitch.

---

## 23. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Backend won't start | `DEBUG=false` requires a real `JWT_SECRET` |
| `ai_configured: false` | No AI key set, or the backend wasn't restarted after adding one |
| Discovery returns 0 leads | Keywords too narrow or minimum fit too high. Add `TAVILY_API_KEY` for LinkedIn/X and web sources |
| Discovered leads have no phone | Tenders, job posts and freelance projects rarely publish contacts. Use **Enrich**, or import your own list |
| Campaign won't launch | Missing Twilio keys, `PUBLIC_BASE_URL` isn't public HTTPS, or the offering isn't approved |
| Call fails instantly | Destination country not enabled in Twilio Geo permissions, or (trial) the number isn't verified |
| Calls worked, then stopped | The free ngrok URL changes on restart. Update `PUBLIC_BASE_URL` and restart |
| Browser test call can't hear you | Use Chrome and allow the microphone, or type. Server-side transcription needs `SARVAM_API_KEY` |
| Mobile app can't reach the API | Build with a public `VITE_API_BASE_URL`, and include both Capacitor origins in `CORS_ORIGINS` |
| 401 errors in the app | Session expired. Sign in again |
| 402 errors | Trial ended. Choose a plan |
| 429 errors | Rate limit reached. Wait a minute |
| Windows: every `git` command fails silently | Git's DLL folder is missing from PATH. Add `C:\Program Files\Git\mingw64\bin` to the user PATH and restart the IDE |

---

## 24. Known limits and roadmap

- **No live phone call has been placed yet.** The Twilio flow is complete and signature-validated but awaits a phone number and a public URL.
- **Contact enrichment.** Public tenders and job posts rarely include phone numbers. EU TED exposes buyer email fields but no telephone field. Next: extract buyer emails from TED, and add a contact-finder integration (company → domain → verified emails with source shown).
- **Follow-up emails are drafted, not sent.** An email provider integration is next.
- **LinkedIn** has no public post-search API, and scraping violates its terms. LinkedIn and X posts are found through Tavily web search and X's official API only.
- **Scaling.** The campaign scheduler and rate limiter run in-process; run one API instance, or move the scheduler to a worker first.
- **Migrations.** Tables come from `create_all`; schema changes on an existing production database need Alembic.
- **Turn-by-turn speech.** Phone speech recognition uses Twilio `<Gather>`. Streaming audio with barge-in (Twilio Media Streams) is the next step.
- **Twilio trial.** Trial accounts can only call verified numbers and play a trial notice before each call.
- **Mobile.** Android and iOS projects are generated but not yet built or tested on a device; iOS builds need a Mac with Xcode.

---

See [AGENTS.md](AGENTS.md) for coding conventions and [docs/SETUP.md](docs/SETUP.md) for the full setup walkthrough.
