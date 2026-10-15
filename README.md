# KHOJ.AI खोज.AI

**AI that finds real work for companies and people, calls to qualify it, and books the meeting.**

*Khoj* (खोज) means "search" in Hindi. KHOJ.AI works for both sides of the work market:

- **Companies** describe what they sell. The AI finds public requirements, tenders and projects that match (always with the original link), scores them, and calls the prospect with a multilingual AI voice agent. Companies can also search for **people** who are open to work and talk to each person's AI agent before booking a real meeting.
- **Individuals** (freelancers, consultants, job seekers) upload a CV or describe their skills. The AI finds matching freelance projects, contract roles, jobs and small tenders. If they choose to be visible, companies can find them, and their personal AI agent answers the company's questions first.
- **Platform admins** get a separate console for approvals, workspaces, fraud flags and the audit log.

One React codebase runs on **Web, Android and iOS** (Capacitor) against a multi-tenant FastAPI backend. Every lead, call, match and metric comes from real use. There is no seeded data and no simulated flow.

> Built for the Futurrizon Technologies hackathon by Parva and Jenil. Submission deadline: **20 September 2026**.

---

## Try it

<!-- Fill in after deployment: live URL and judge logins. -->
- **Live app:** added after deployment.
- **Judge logins:** company, individual and admin accounts are created by
  [backend/scripts/prepare_demo_accounts.py](backend/scripts/prepare_demo_accounts.py) and listed here before submission.
- Deploy and submission steps: **[docs/SUBMISSION.md](docs/SUBMISSION.md)**.

**A 5-minute tour**

| As a… | Do this |
|---|---|
| Company | **Lead Discovery** → Run discovery → open a lead to see why it scored as it did and the link to the original post → **Live Call Demo** to talk to the AI sales agent → open the call for the summary, qualification and follow-up email |
| Company | **Find People** → describe a role → open a person → talk to their AI agent → propose a meeting |
| Individual | **My Profile** (built by AI from a CV) → **Find Opportunities** → **Companies** to see who wants to talk → accept a meeting |
| Admin | **Overview** → **Approvals** → **Fraud Flags** → **Audit Log** |

---

## Contents

1. [Project status](#1-project-status)
2. [Three interfaces](#2-three-interfaces)
3. [How it works](#3-how-it-works)
4. [Features](#4-features)
5. [Architecture and tech stack](#5-architecture-and-tech-stack)
6. [Repository layout](#6-repository-layout)
7. [Quick start](#7-quick-start)
8. [Configuration reference](#8-configuration-reference)
9. [API keys: what each unlocks and where to get it](#9-api-keys-what-each-unlocks-and-where-to-get-it)
10. [Lead discovery](#10-lead-discovery)
11. [Lead scoring and source transparency](#11-lead-scoring-and-source-transparency)
12. [Talent marketplace](#12-talent-marketplace)
13. [AI voice calling](#13-ai-voice-calling)
14. [Campaigns](#14-campaigns)
15. [Call-drop recovery](#15-call-drop-recovery)
16. [Plans, quotas and entitlements](#16-plans-quotas-and-entitlements)
17. [Roles, notifications and admin](#17-roles-notifications-and-admin)
18. [CRM integration, webhooks and public API](#18-crm-integration-webhooks-and-public-api)
19. [Security, privacy and fraud controls](#19-security-privacy-and-fraud-controls)
20. [API reference](#20-api-reference)
21. [Data model](#21-data-model)
22. [Frontend](#22-frontend)
23. [Mobile apps (Android / iOS)](#23-mobile-apps-android-ios)
24. [Deployment](#24-deployment)
25. [Testing and verification](#25-testing-and-verification)
26. [Troubleshooting](#26-troubleshooting)
27. [Known limits and roadmap](#27-known-limits-and-roadmap)

---

## 1. Project status

| Area | Status |
|---|---|
| Registration, workspaces, trial, roles | ✅ Working |
| Three separate interfaces (company, individual, admin) | ✅ Working, checked in a browser at desktop and phone width |
| AI understanding of a company website, documents or a person's CV | ✅ Working |
| Offering validation + admin approval queue | ✅ Working |
| Lead and opportunity discovery from public sources | ✅ Working with no extra keys. Every lead links to its original post |
| Explainable scoring and qualification | ✅ Working |
| Market intelligence (tech stack, hiring, funding, competitors) | ✅ Working. Written by the same AI pass as the approach, shown on the lead page and included in exports. Inferred signals, not verified facts |
| CSV / XLSX import with mapping, dedupe, validation | ✅ Working |
| Browser test call → transcript → AI analysis | ✅ Working: summary, qualification, interest score, follow-up email draft |
| Talent marketplace: AI-ranked people search, conversations with a person's AI agent, meetings | ✅ Working end to end with two real accounts |
| Privacy notice and self-service account deletion | ✅ Working. Deletion verified to remove the person from the other side's view |
| PostgreSQL | ✅ Full flow verified on PostgreSQL 18 (every route group, real AI) as well as SQLite |
| Campaign engine (windows, retries, voicemail, recurrence) | ✅ Built. Refuses to launch without telephony, as intended |
| HubSpot, signed webhooks, public API | ✅ Built, with a durable delivery queue: events are stored, retried with backoff, and their outcome is shown in Settings → CRM & integrations. HubSpot still needs checking against a real portal |
| **Real phone calls (Twilio)** | ✅ **Live call placed and completed (19 Sep 2026)**: 64 seconds, 7 turns, outbound to a verified number on a Twilio trial. The agent introduced itself, answered a question from the approved FAQs, recognised a callback request and scheduled it. See [The first live call](#the-first-live-call) |
| Indian-language natural voices (Sarvam) | ✅ Verified live (18 Sep 2026): the key returns real synthesised audio. Not yet heard on a phone call |
| Changing language during a call | ⚠️ Built (25–26 Sep 2026) and covered by tests with mocked providers. Not yet tried on a real call: Twilio's multilingual recognizer (`deepgram_nova-3`, `multi`) has not been confirmed on this account, and automatic switching covers English, Hindi, Spanish, French, German and Portuguese only. See [Changing language during a call](#changing-language-during-a-call) |
| LinkedIn / X / web discovery (Tavily) | ✅ Verified live (18 Sep 2026): real LinkedIn and X posts are fetched and qualified. Yield is low — see [Discovery source quality](#discovery-source-quality) |
| Stripe checkout | ⚠️ Integrated. Needs `STRIPE_SECRET_KEY`; without it, paid plan changes are blocked |
| Android / iOS apps | ⚠️ Capacitor projects ready and branded KHOJ.AI. Not yet built on a device; iOS needs a Mac |
| Deployment | ⚠️ Render blueprint ready (free plan). Migrations, health checks and a backup/rollback procedure are in place ([Operations](docs/OPERATIONS.md)). Not yet deployed |
| Sending follow-up emails | ❌ Drafted by AI, not sent |

---

## 2. Three interfaces

The same app shows a different console depending on who signs in.

| Interface | Who | Menu |
|---|---|---|
| **Company** | A business account (a team workspace) | Overview · Lead Discovery · Lead Management · Qualification Review · Campaigns · Find People · Conversations · Meetings · Voice Agents · Live Call Demo · Performance Analytics · CRM & Integrations · Workspace & Billing · Settings |
| **Individual** | A freelancer, consultant or job seeker | Work Radar (overview) · Find Opportunities · Opportunities · Companies · Meetings · Voice Agents · Live Call Demo · My Profile · Workspace & Billing · Settings |
| **Admin** | Emails listed in `PLATFORM_ADMIN_EMAILS` | Overview · Workspaces · Approvals · Fraud Flags · Audit Log |

The account type is chosen at registration. Every AI prompt adapts to it: a company's discovery looks for B2B buyers, while an individual's looks for projects and roles that one person can win.

---

## 3. How it works

**Company journey**

| # | Step | Implementation |
|---|---|---|
| 1 | Register and start a free trial | `POST /auth/register` creates a workspace on a 14-day trial with quotas |
| 2 | Describe the business | Onboarding: same-domain website crawl, document upload (PDF, DOCX, TXT, MD, CSV, XLSX), free-text description → `POST /business/analyze` |
| 3 | AI researches the business | The LLM extracts services, value propositions, ideal customer, buyer-intent search phrases and call FAQs. Everything is editable |
| 4 | Choose Lead Generation, AI Calling, or both | `PUT /business/products`, plus plans and billing |
| 5 | Validate the offering | AI suitability verdict `approved` / `rejected` / `needs_review`, with an admin approval queue. AI calling stays locked until approved |
| 6 | Discover leads | Connectors → keyword pre-filter → LLM qualification (strict no-invention rules) → company-website enrichment with per-field provenance |
| 7 | Work the leads | Filters, bulk actions, CSV export, CSV/XLSX import, HubSpot import, public API |
| 8 | Call | Campaigns with calling windows in each prospect's time zone, or a single call now. Browser test calls need no phone |
| 9 | Follow up | Post-call analysis (qualification, interest score, sentiment, next step, follow-up email). Interested prospects go to the team, HubSpot and webhooks |
| 10 | Hire people | Find People → talk to a person's AI agent → propose a meeting |

**Individual journey**

1. Register as an individual. A brand name is optional.
2. Upload a CV, link a portfolio or describe your skills. The AI writes a headline like "Data Engineer — Python, Snowflake, 8 years", plus skills, experience and availability.
3. Choose whether companies can find you (**Let companies find me**). You can change it any time in My Profile.
4. **Find Opportunities** searches freelance platforms, job boards and tenders for work that fits you, each labelled as a project, job, tender or post.
5. When a company is interested, it talks to your AI agent first. You see the conversation and its summary under **Companies**, then accept or decline the meeting.

---

## 4. Features

**Understanding a company or a person**
- Crawls up to 6 same-domain pages of a website, plus up to 5 uploaded documents (10 MB each).
- Companies: services, value propositions, ideal customer, FAQs and buyer-intent search phrases.
- Individuals: professional headline, skills, role titles, experience, availability, rate and locations.
- Scores how suitable an offering is for AI selling and sends unclear cases to an admin.

**Lead and opportunity generation**
- 11 discovery connectors, 6 of which need no key. See [Lead discovery](#10-lead-discovery).
- Relevance pre-filter, then LLM qualification that may only use facts present in the source.
- Four-factor explainable fit score, exact-quote evidence and AI reasoning on every lead.
- Each discovered opportunity is labelled `tender`, `project`, `job` or `post`, with a filter.
- Import from CSV/XLSX (up to 5,000 rows) with column mapping, dedupe and phone validation; export to CSV or Excel.
- Per-lead actions: rescore, an AI brief on how to approach (a first-person pitch for individuals), company-website enrichment.

**Market intelligence**
- Every lead can carry a technology-stack estimate, hiring and funding signals, and the competitors likely to be bidding for the same work.
- Written by the same AI pass that drafts the approach, so it costs no extra call, and shown on the lead page.
- These are inferred from the requirement and the company's public details. They are signals to open a conversation with, not verified facts, and the UI says so.

**Talent marketplace**
- Individuals publish a profile only if they opt in. Email and phone are never shown to companies.
- Companies describe a role; people are ranked by AI on skills, experience and availability.
- A company talks to the person's AI agent, which answers only from that person's profile, then gets a summary with open points and a suggested next step.
- Meeting proposals with a video-call link; the individual accepts or declines.

**AI calling**
- Outbound and inbound phone calls through Twilio, in 17 languages.
- Browser test calls (microphone or typed) using the same agent, FAQs and analysis as real calls.
- **Unanswered calls are retried automatically** — every 2 hours by default, up to 3 attempts. Campaigns use
  their own interval and attempt limit; a one-off "Call now" uses `CALL_RETRY_MINUTES` / `CALL_MAX_ATTEMPTS`.
  A retry is never placed in the middle of the prospect's night: it is pushed to the next 09:00–18:00 weekday
  slot in their own time zone. Anyone can cancel a scheduled retry from the call page.
- **Voicemail is written by the AI for each prospect**: who is calling, why — summarised from their own posted
  requirement — and the exact time of the next automatic attempt. It says it is an AI, speaks the call's
  language, and may not state a phone number, price or deadline it was not given. A workspace can override it
  with a fixed message per campaign.
- Recordings and prospect-requested callbacks.
- Post-call analysis: need, budget, decision-maker and timeline; interest level and score; sentiment; summary; next step; follow-up email draft.
- Compliance: the agent says it is an AI and that the call may be recorded, and adds the number to Do-Not-Call the moment someone asks.

**Campaigns and follow-up**
- Time-zone-aware calling windows, attempts and retry interval, concurrency limits, recurrence.
- Auto-enrolment of newly discovered leads above a fit threshold.
- Interested prospects are handed to the team, pushed to HubSpot and announced by webhook.

**Platform**
- Multi-tenant workspaces, roles, team members, notifications, analytics.
- Plans, quotas and usage metering (leads, voice minutes, AI requests, discovery runs).
- Audit log, rule-based fraud detection, Do-Not-Call list, rate limits, encrypted secrets.
- Privacy notice and self-service account deletion.
- Interface in English, हिन्दी, ગુજરાતી and Español — navigation, page headings and shared controls, falling back to
  English for the rest. The switcher is reachable on desktop and inside the phone drawer, so the Capacitor apps can
  change language too. A high-contrast "terminal" design that works at phone width.

---

## 5. Architecture and tech stack

```
React 19 + Vite + Tailwind (web)  ──┐
Capacitor Android / iOS shells   ──┼──►  FastAPI  ──►  PostgreSQL (SQLite locally)
                                   │       │
                                   │       ├─ LLM: OpenRouter / Groq / OpenAI / Gemini (auto-detected)
                                   │       ├─ Speech: Sarvam (STT + natural Indian-language TTS)
                                   │       ├─ Telephony: Twilio (calls, voicemail detection, recordings, webhooks)
                                   │       ├─ Discovery: EU TED, UK Contracts Finder, Freelancer.com, Remotive,
                                   │       │   Jobicy, Hacker News (keyless); Reddit, LinkedIn/X and web via
                                   │       │   Tavily, X API, SAM.gov (keyed); company-domain lookup
                                   │       ├─ Marketplace: AI ranking, per-person AI agents, meetings (Jitsi links)
                                   │       ├─ CRM: HubSpot, HMAC-signed webhooks, public leads API
                                   │       └─ APScheduler: campaign engine tick + continuous discovery
Twilio  ──── webhooks (answer / turn / status / recording / inbound) ────►
```

| Layer | Technology |
|---|---|
| Frontend | React 19.2, TypeScript 6.0, Vite 8, Tailwind CSS 3.4, react-router 7, Recharts 3, lucide-react |
| Design | Space Grotesk, Inter and JetBrains Mono; square corners, hard offset shadows, high-contrast palette |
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

## 6. Repository layout

```
.
├── backend/
│   ├── app/
│   │   ├── main.py              app, middleware, routers, scheduler lifecycle, /health
│   │   ├── config.py            every environment variable and its default
│   │   ├── db.py                async engine (SQLite ↔ Postgres URL normalisation), startup migrations
│   │   ├── models/db_models.py  all tables (see Data model)
│   │   ├── core/                security, entitlements, fraud, activity (audit/notify/usage),
│   │   │                        middleware (rate limits, headers), serializers
│   │   ├── services/            business_analyzer, persona (company vs individual prompts),
│   │   │                        connectors, discovery, scoring, talent (ranking + person agents),
│   │   │                        voice_agent, call_analysis, campaign_engine, telephony, scheduler,
│   │   │                        integrations, languages, timezones, phones, web_fetch, documents,
│   │   │                        gemini_service (LLM router), voice_service (Sarvam), audio_cache
│   │   ├── routers/             auth, business, discovery, leads, campaigns, calls, voice, talent
│   │   │                        (talent, matches, meetings), workspace, notifications, analytics,
│   │   │                        billing, admin, integrations, twilio_webhooks
│   │   └── prompts/             business analysis, lead extraction, approach, call agent, call analysis,
│   │                            talent agent, talent match, talent session summary
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── src/
│   ├── lib/                     api client, auth context + route guards, persona, types, i18n, formatting
│   ├── components/ui/           Badge, Button, Card, Common, Drawer, Field, Modal, ScoreRing
│   ├── components/shell/        AppLayout (three consoles, notifications, mobile drawer), ErrorBoundary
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

## 7. Quick start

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
.venv/Scripts/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: http://127.0.0.1:8000/api/v1/health
- Interactive API docs: http://127.0.0.1:8000/docs

### Frontend

From the project root, in a second terminal:

```bash
npm install
echo VITE_API_BASE_URL=/api/v1 > .env.local   # use the dev proxy (recommended, avoids CORS and IPv6 issues)
npm run dev                                    # http://localhost:5173
```

The Vite dev server forwards `/api` to `http://127.0.0.1:8000`. Without `.env.local`, the app calls `http://localhost:8000/api/v1` directly.

### Adding keys safely (Windows)

Keys belong only in `backend/.env`, which git ignores. Never paste them into chats or commit them.

```bash
powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 TAVILY_API_KEY tvly-xxxxx
powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 -List     # shows set/empty, masks secrets
```

Restart the backend after changing keys.

### First run
1. Register at http://localhost:5173/register as a **Company**. Use an email listed in `PLATFORM_ADMIN_EMAILS` for a separate admin account.
2. Onboarding: give a website, a description or documents. A ready-made sample is [samples/Cloudwise-M365-Services-Brochure.docx](samples/Cloudwise-M365-Services-Brochure.docx).
3. Review what the AI understood. Correct anything wrong, especially the FAQs: the voice agent may only state facts from them.
4. **Lead Discovery** → Run discovery (about a minute). Every lead links to its original public post.
5. **Lead Management → Import** using [samples/sample-leads.csv](samples/sample-leads.csv). It contains 3 valid rows and 2 deliberately invalid ones to show validation.
6. Open a lead → **Test call in browser**. Speak (Chrome) or type, then **End** to see the transcript, qualification, interest score and follow-up email.
7. In a private window, register as an **Individual** with a CV and switch on **Let companies find me**. Back in the company account, **Find People** finds that person.
8. If an offering shows "needs review", sign in as the platform admin → **Approvals** → approve. AI calling unlocks.

---

## 8. Configuration reference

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
| `ACCESS_TOKEN_MINUTES` | `60` | Access-token lifetime. Short by design: the client renews it automatically |
| `SESSION_DAYS` | `30` | How long a session can be renewed before signing in again |
| `SESSION_IDLE_DAYS` | `7` | A session unused for this long ends |
| `ENCRYPTION_KEY` | derived from `JWT_SECRET` | Fernet key for tenant secrets (Twilio, HubSpot, webhook secret) |
| `TRIAL_DAYS` | `14` | Free-trial length |
| `PLATFORM_ADMIN_EMAILS` | empty | Comma-separated emails that become platform admins at registration |
| `SIGNUP_ALERT_PER_IP_PER_DAY` | `10` | Sign-ups from one IP in 24 hours before an admin fraud flag |
| `SIGNUP_BLOCK_PER_IP_PER_DAY` | `50` | Sign-ups from one IP in 24 hours before sign-up is blocked. Keep it high: offices, campuses and events share one address |

**AI and voice**

| Variable | Default | Purpose |
|---|---|---|
| `OPENROUTER_API_KEY` / `GROQ_API_KEY` / `GEMINI_API_KEY` / `OPENAI_API_KEY` | empty | At least one is required |
| `AI_PROVIDER` | `auto` | `auto`, `openrouter`, `groq`, `gemini` or `openai` |
| `AI_MODEL` | provider default | Model override, e.g. `openai/gpt-4o-mini` |
| `OPENROUTER_API_KEYS` / `GROQ_API_KEYS` / `GEMINI_API_KEYS` / `OPENAI_API_KEYS` | empty | Key chaining: several keys per provider, comma-separated (see below) |
| `AI_PROVIDER_ORDER` | built-in order | Providers to try in turn for work where quality matters, e.g. `groq,openrouter,gemini` |
| `AI_FAST_PROVIDER_ORDER` | `AI_PROVIDER_ORDER` | The same for work someone is waiting on as it happens: the agent's reply on a live call, Ask KHOJ |
| `OPENROUTER_MODELS` | `openai/gpt-4o-mini` | OpenRouter models to try in turn |
| `SARVAM_API_KEY` | empty | Natural Indian-language TTS and speech recognition |
| `SARVAM_API_KEYS` | empty | Several Sarvam keys, used in turn like the AI keys |
| `SARVAM_STT_MODEL` / `SARVAM_TTS_MODEL` / `SARVAM_TTS_SPEAKER` | `saaras:v3` / `bulbul:v3` / `priya` | Sarvam model and voice |
| `MULTILINGUAL_STT` | `true` | Speech recognition that can hear a prospect change language mid-call. `false` keeps it to the call's current language |
| `MULTILINGUAL_SPEECH_TIMEOUT_SECONDS` | `1` | Pause that ends an utterance when the multilingual recognizer is used |

**Key chaining.** Free tiers limit each key — and each model on a key — separately. Give a
provider several keys (`GROQ_API_KEYS=k1,k2,k3`) and requests take turns across them. A key
that is rate-limited rests for about a minute and one that is refused (revoked, out of credit)
for half an hour, while the next key answers. A model the provider reports as busy for everyone
("high demand", 503) or retired (404) is skipped on every key. When all of a provider's keys are
out, the next provider in the order answers. Work someone is waiting on as it happens is marked
`fast` in code and goes to `AI_FAST_PROVIDER_ORDER` with each provider's quickest models first;
everything else goes to `AI_PROVIDER_ORDER` with the strongest models first
(`services/key_pool.py`, `services/gemini_service.py`). Gemini is called with each request's
own key over REST, so several Gemini keys work at once. Sarvam (`SARVAM_API_KEYS`) and Tavily
(`TAVILY_API_KEY=k1,k2`, `services/tavily.py`) take turns across their keys the same way.

**Telephony, discovery, billing, engine**

| Variable | Default | Purpose |
|---|---|---|
| `TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_PHONE_NUMBER` | empty | Platform calling. All three are needed |
| `PLATFORM_CALL_ALLOWLIST` | empty | Comma-separated E.164 numbers the platform's Twilio number may call. **Set it on any public deployment**, since anyone can register. Empty means no restriction. Workspaces using their own Twilio account are not limited |
| `TAVILY_API_KEY` | empty | LinkedIn/X posts and web search sources. Several keys, comma-separated, are used in turn; one whose monthly searches are used up rests while the next answers |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | empty | Reddit source (OAuth) |
| `X_BEARER_TOKEN` | empty | X official recent-search API |
| `SAM_GOV_API_KEY` | empty | US government tenders |
| `DISCOVERY_INTERVAL_HOURS` | `6` | Continuous discovery interval |
| `STRIPE_SECRET_KEY` | empty | Stripe Checkout. Without it, paid plan changes are blocked |
| `BILLING_CURRENCY` | `usd` | Checkout currency |
| `RUN_SCHEDULER` | `true` | Campaign engine and continuous discovery. Set `false` in tests. Ticks take a leased lock, so several instances are safe |
| `CAMPAIGN_TICK_SECONDS` | `30` | How often the campaign engine runs |
| `MAX_CONCURRENT_CALLS_PER_TENANT` | `3` | Simultaneous calls per workspace |

**Frontend**

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | API base URL, baked in at build time. Use `/api/v1` locally with the dev proxy; a full `https://…/api/v1` URL for deployed and mobile builds |

---

## 9. API keys: what each unlocks and where to get it

| Key | Unlocks | Where to get it | Free tier |
|---|---|---|---|
| OpenRouter / Groq / Gemini / OpenAI | **Required.** Profile analysis, qualification, ranking, all AI agents, call analysis | https://openrouter.ai/keys · https://console.groq.com/keys | Yes |
| Twilio SID, token, number | Real outbound and inbound calls, voicemail, recordings | https://www.twilio.com/try-twilio | Trial credit; verified numbers only |
| `PUBLIC_BASE_URL` via ngrok | Lets Twilio reach a local backend (not needed once deployed) | https://dashboard.ngrok.com/signup | Yes |
| Sarvam | Natural Indian-language voices; microphone transcription in browser test calls | https://dashboard.sarvam.ai | Yes |
| Tavily | LinkedIn and X public posts, company and directory web search | https://app.tavily.com | Yes |
| Reddit | Reddit communities | https://www.reddit.com/prefs/apps (app type **script**) | Yes |
| SAM.gov | US government tenders | https://sam.gov → Account Details → API key | Yes |
| X bearer token | X official recent search | https://developer.x.com | Search needs a paid tier |
| Stripe | Paid plan checkout | https://dashboard.stripe.com/test/apikeys | Test mode |
| HubSpot private-app token | CRM import and push. **Entered in the app** (Settings → CRM & integrations), not in `.env` | https://app.hubspot.com → Settings → Integrations → Private Apps (scopes `crm.objects.contacts.read`, `crm.objects.contacts.write`) | Free CRM |

`GET /api/v1/health` reports `ai_configured`, `speech_configured` and `telephony_configured`.

---

## 10. Lead discovery

A discovery run builds search queries from the company or person profile, queries each selected source, drops posts that don't mention the relevant terms (word-boundary match, with a stoplist of generic words and job-title words), has the LLM qualify the rest, then scores, deduplicates and stores the leads.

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

**Keyword** sources receive short service or skill terms. **Phrase** sources receive buyer-intent sentences ("looking for a freelance React developer"), because web search handles natural language well. Sources whose key is missing are shown as unavailable in the source picker. `GET /discovery/sources` returns the list with availability.

Runs execute in the background; poll `GET /discovery/runs/{id}`. Completed runs raise a `discovery.completed` notification and webhook. On Growth and Enterprise, continuous discovery re-runs every `DISCOVERY_INTERVAL_HOURS`.

---

## 11. Lead scoring and source transparency

**Fit score** — the LLM rates three dimensions from 0 to 100; freshness is computed from the post date; the weighted total is computed in code so it always matches its parts.

| Factor | Weight | Source |
|---|---|---|
| Buying intent | 35% | LLM, with quoted evidence |
| Fits who you serve | 30% | LLM, against the company's ideal customer or the person's skills |
| Urgency | 20% | LLM |
| Freshness | 15% | Post age: ≤2 days 100 · ≤7 85 · ≤14 70 · ≤30 50 · ≤60 30 · older 15 · unknown 50 |

Fit labels: **Excellent** ≥ 85 · **Strong** ≥ 70 · **Moderate** ≥ 50 · **Weak** below 50.

**Source transparency** — contact details are stored only when they literally appear in the source post or on the company's public website. Each lead records its `source_platform`, `source_url`, `source_posted_at`, and a `field_sources` map saying where every field came from: `source_post`, `company_website:<url>`, `csv_import` or `user`.

Lead origins: `discovered`, `imported`, `manual`, `crm`.
Lead statuses: `new`, `reviewed`, `in_campaign`, `contacted`, `callback`, `interested`, `not_interested`, `handed_off`, `do_not_call`.

**Market intelligence** — `POST /leads/{id}/approach` returns `marketIntelligence` alongside `recommendedApproach`. Anything that can be checked is checked first, and the AI fills only what cannot be:

| Field | Where it comes from |
|---|---|
| `techStack` | **Observed.** The prospect's own homepage is fetched and fingerprinted (script URLs, meta generators, framework markers). Falls back to inference when the site can't be read |
| `hiringSignal` | **Observed.** A careers link on their own site, or an open role they posted to a public job board. `No signals detected` when neither exists |
| `fundingSignal` | **Observed** via news search (needs `TAVILY_API_KEY`); the headline must name the company and mention funding before it counts |
| `competitorInsight` | **Inferred** — no free public source exists for this |
| `currentNeed` | **Inferred** from the requirement text |

Each field carries an `evidence` entry — `{"basis": "observed" | "inferred", "sources": [{label, url}]}` — and the lead page prints the badge and the links beside the signal, so a salesperson can tell which lines they can safely repeat to a prospect. The verified findings are also passed into the prompt, so the model agrees with the evidence rather than competing with it.

Observation never fails the request: an unreachable website or a missing Tavily key just means that field falls back to inference. See `app/services/market_intel.py`.

**Export columns** — `id`, `status`, `fit_total`, `fit_label`, `interest_score`, `hot`, `prospect_name`, `title`, `company_name`, `company_website`, `company_industry`, `company_size`, `email`, `phone`, `linkedin_url`, `location`, `country`, `timezone`, `source_platform`, `source_url`, `source_posted_at`, `requirement_title`, `evidence`, `field_sources`, `origin`, `created_at`. Strings that begin with `=`, `+`, `-` or `@` are written as text, so a source post can never execute as a spreadsheet formula.

**Saved segments and enrichment queue** - Save, update and delete workspace filter sets; export the same matching leads to CSV or Excel; queue all eligible leads for public-website enrichment with retry and outcome tracking. See [UI checks and processing details](docs/LEAD_WORKFLOWS.md).

**Opportunity type** — every discovered lead is labelled from its source: `tender` (TED, UK Contracts Finder, SAM.gov), `project` (Freelancer.com), `job` (Remotive, Jobicy) or `post` (Hacker News, Reddit, LinkedIn, X, web). It appears as `opportunityType` in the API, as a badge in the app, and as the `oppType` filter on `GET /leads` and `GET /leads/export.csv` and `GET /leads/export.xlsx`.

---

## 12. Talent marketplace

**Profiles.** An individual's profile is built by AI during onboarding from their CV, portfolio or description: headline, summary, skills, role titles, years of experience, seniority, engagement types (freelance, contract, part-time, full-time), availability, hours per week, notice period, rate, locations, remote preference, languages and an agent name. Everything is editable under **My Profile**. A profile is searchable only while **Let companies find me** is on.

**Search.** A company describes a role (title, description, skills, filters for availability, engagement, remote and minimum years). Only published profiles that are not marked unavailable are considered. The AI ranks candidates with explicit weights:

| Factor | Weight |
|---|---|
| Skills | 50% |
| Experience | 30% |
| Availability | 20% |

Each result shows the score, the reasons and the person's professional details, never their email or phone. When nobody is open to work yet, the search says so rather than showing an empty list.

**Matches and agent conversations.** Opening a person creates a *match* for that role. The company talks to the person's AI agent, which answers only from the profile, doesn't invent commitments, and hands decisions (rates, start dates) back to the person. Ending the conversation produces a summary, the questions asked, open points and a suggested next step. Both sides see the match; the individual sees it under **Companies**.

Match statuses: `new` → `agent_talked` → `meeting_proposed` → `meeting_confirmed`.

**Meetings.** The company proposes a time, duration, time zone and agenda. A video-call link (Jitsi) is created. The individual accepts or declines; declining returns the match to `agent_talked`. Meeting statuses: `proposed`, `confirmed`, `declined`.

---

## 13. AI voice calling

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

Languages without a Sarvam voice use Twilio `<Say>`. Indian-language agents code-switch to English for technical terms, as a bilingual professional would.

### Changing language during a call

The language picked before a call is where it starts. The agent switches on its next reply when the prospect asks
("Can we speak in Hindi?", "Hindi mein baat karo", "Gujarati ma vaat kariye?") or clearly starts speaking another
language, and keeps the whole conversation, qualification answers and any pending question. Both ways stay
available for the whole call. The decision is made in code, not by the model (`services/language_switch.py`,
which documents the full policy):

- A negated language is dropped ("Hindi mein nahi, English mein bolo" means English). Mentioning a language ("my
  customers speak Hindi", "a Hindi website") is not a request. An unclear request gets a short question back; a
  language not offered gets an apology and the ones that are. The call carries on either way.
- "Haan", "okay", names, numbers and product terms never switch. One clear sentence in another language does;
  weaker evidence has to come twice. Evenly mixed Hinglish changes nothing.
- A language the prospect asked for is protected, not locked: for the next two turns only a clear sentence in
  another language counts, and it must come twice in a row; after that one clear sentence switches. Weak or mixed
  speech never undoes it. After a switch the agent made on its own, it needs two clear sentences in a row to move
  again for three turns, and always to go straight back.
- Asking to change language is never consent to a text, a meeting or a transfer. A reply to the text offer that
  asks, defers ("Okay, first tell me about the product") or changes language keeps the offer open.

What each language can do end to end. "Documented" means the provider's documentation says so; nothing here
has been tried on a live call yet except where the last column says so.

| Language | Phone: recognition | Phone: switching | Reply (model) | Voice |
|---|---|---|---|---|
| English (US, India, UK) | Twilio Deepgram nova-3 `multi` (documented) | Automatic, both ways | gpt-oss / Gemini | Sarvam (en-IN); Twilio Polly otherwise |
| Hindi | Twilio Deepgram nova-3 `multi` (documented) | Automatic, both ways | gpt-oss: evaluated in its model card | Sarvam; Twilio Polly Aditi (documented hi-IN) |
| Spanish, French, German, Portuguese | Twilio Deepgram nova-3 `multi` (documented) | Automatic, both ways | gpt-oss: evaluated in its model card | Twilio Polly (documented) |
| Gujarati, Marathi, Bengali, Tamil, Telugu, Kannada, Malayalam, Punjabi | That language only (Twilio's default model; each locale not checked against Google STT V2's list) | **Only by asking**, and only if the request is understood in that language; a switch cannot be heard | Bengali evaluated for gpt-oss; the others not in its model card | Sarvam; Twilio Google voices (documented) |
| Arabic | ar-AE only | **Only by asking** (as above) | gpt-oss: evaluated in its model card | Twilio Polly Zeina, language `arb` (documented) |
| Anything else | — | Not offered: apology and the options | — | — |

Live verification so far: one English phone call (19 Sep 2026) and Sarvam returning real audio (18 Sep 2026).
Whether this Twilio account accepts `deepgram_nova-3` with `multi` has not been checked; `MULTILINGUAL_STT=false`
goes back to single-language recognition. Twilio reports no detected language, so on the phone the words alone
decide. Browser test calls use Sarvam's automatic language detection (documented: `language_code="unknown"`
returns `language_code` and `language_probability`) for Indian languages and Indian English, and the browser's
own one-language recognizer otherwise. The call page shows where a call started, the language it is in now, each
switch, and, on phone calls, what switching is possible from there.

### How a phone call works
1. The campaign engine (or **Call now**) checks the Do-Not-Call list, quotas, rate limits and the platform call allow-list, then dials through Twilio with recording on, a 25-second ring timeout and answering-machine detection.
2. `POST /twilio/voice/answer` — a person answered: the agent greets, says it is an AI calling for the company and that the call may be recorded, and asks the first question. A machine answered: the voicemail message plays.
3. `POST /twilio/voice/turn` — each utterance arrives from `<Gather>` speech recognition; the agent answers from the business profile and FAQs only, and decides the intent: `continue`, `interested`, `callback`, `not_interested`, `do_not_call`, `handoff` or `end`.
4. `POST /twilio/voice/status` and `/recording` — final status, duration and recording are stored; retries or callbacks are scheduled.
5. Post-call AI analysis produces the qualification (need, budget, decision-maker, timeline), interest level (`hot`, `warm`, `cold`, `not_interested`) and score, sentiment, summary, next step and a follow-up email.
6. An interested prospect is marked `handed_off`: the AI stops calling them, the team is notified, HubSpot and webhooks are updated.

**Asking for a person** — set a handoff number under Settings -> Calling and a prospect who asks to speak to
someone is transferred there with TwiML `<Dial>` while still on the line, but only while that person is taking
transfers: a switch in the "Call now" dialog and on a live call (and Settings), plus optional hours. The person's phone rings first and they
hear who is waiting and why; only pressing 1 connects the prospect, so their own voicemail can never take the
call. If nobody does, Twilio hands the call back (`/twilio/voice/transfer/result`) and the agent returns to
arrange a call back — the prospect is never dropped. One transfer per call; each step is recorded in the
transcript (`services/handoff.py`). Leave the number empty, or switch transfers off, and the agent says a
colleague will be in touch instead.

**Guided tour** — on a first visit the app says in one sentence what it is for and shows the whole journey
(find → check → practise → call → review → follow up) as an animated strip. The tour then dims the page and
lights one menu item at a time, gliding between them, with a card saying what that stage does, what you do there
and what it earns you, plus Skip / Back / Next. It then lights the Overview page's shortcut buttons (Discover
leads, Import leads, New campaign; any the workspace doesn't show are skipped). It ends on an action ("Find my first buyers"). Freelancers get
their own shorter version. It is remembered per user in the browser and can be replayed from **Website
walkthrough** in the top bar (`lib/tour.ts`, `components/shell/GuidedTour.tsx`).

**Journey tracker** — the dashboard keeps the tour's journey as a strip lit from the workspace's own data
(`GET /analytics/journey`): leads found, leads checked, practice calls, phone calls, conversations, buyers who
said yes. "Do this next" names the first stage still to do — or, when AI calling is locked, what unlocks it
(plan, approval, phone line) — and **Show me** lights the button for it, the way the tour does
(`components/shared/JourneyTracker.tsx`).

**Ask KHOJ** — a help button on every page. Ask "how do I…?" in your own words and language; the answer comes
only from the written help guide in `services/help_guide.py` (`POST /help/ask`). The AI picks the guide topic and
phrases it in the person's language; which page opens and which button **Show me** lights up comes from the
topic, never from the AI, and the AI is told truthfully whether calling is locked and why. With no AI key the
question is matched to a topic by its words and the written English answer is returned.

**Key moments on a call** — a finished call's page shows a timeline marking where the buyer pushed back,
showed interest, asked for a callback or a person, switched language, and where KHOJ stopped the agent saying
something unapproved. Choosing one jumps to those lines and says which of the agent's rules it followed. Every
moment comes from what the live call recorded on its transcript lines (the agent's objection flag and, now, the
outcome it decided on that line), not from a later guess (`lib/moments.ts`).

**Booking link by text** — when SMS (SMSGate) and Calendly are configured, a prospect who asks for a
person is first asked: *"I can text you a link to choose a suitable time with our team. Shall I send it
to this number?"* The answer is read by code, not the model: only a clear yes records consent (a system
line in the transcript), creates one booking invite for that call and queues one SMS to
`FRONTEND_URL/b/<token>`. A no falls back to the transfer or callback above. The page embeds the
Calendly event; when Calendly reports a booking, the backend confirms it through Calendly's read API
(free plan — no webhooks) before anything says "booked"; if the tab closes first, the same API is
searched for the invite's token before any follow-up. STOP replies arrive as the gateway phone's
signed `sms:received` webhook (SMSGate has no readable inbox in Cloud mode) — register it with
`scripts/register_sms_webhook.py`. Automatic follow-up calls are **off by default**
(`BOOKING_FOLLOWUP_ENABLED`); when on, the AI calls once, `BOOKING_FOLLOWUP_MINUTES` after the text was
*confirmed sent*, inside the prospect's calling hours, after checking Calendly and the gateway phone
right before dialling. It never calls about a text that failed or was never confirmed, or someone who
booked, replied STOP, is on Do-Not-Call or was stopped, and it pauses rather than guesses when Calendly
or the gateway phone cannot be checked. Progress is shown on the lead and call pages; settings and a
test SMS are under Settings → Calling. Keys: `SMSGATE_*`, `CALENDLY_*`, `BOOKING_*` in
[backend/.env.example](backend/.env.example); rollout in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#booking-links-by-sms-railway).

Call statuses: `queued`, `ringing`, `in_progress`, `completed`, `no_answer`, `busy`, `failed`, `voicemail`, `canceled`.

**Inbound calls** — point the Twilio number's voice webhook at `<PUBLIC_BASE_URL>/api/v1/twilio/voice/inbound` and its status callback at `/api/v1/twilio/voice/status` (HTTP POST).

**Browser test calls** — `POST /voice/sessions` starts a call on the `web` channel. It uses the same agent and analysis, with no phone or Twilio needed.

**Own telephony** — on Growth and above, a workspace can use its own Twilio account (Settings → Calling). Credentials are checked against Twilio and stored encrypted.

---

## 14. Campaigns

| Setting | Default | Notes |
|---|---|---|
| Mode | `calling_only` | or `leads_and_calling`, which auto-enrols newly discovered leads |
| Auto-enrol minimum fit | 75 | For `leads_and_calling` |
| Language / agent name | `en` / Rizzon | Any of the 17 languages; the agent's name is editable per campaign |
| Objective and qualifying questions | — | Steer the conversation |
| Start | now | or a scheduled time |
| Calling window | 09:00–18:00 | In each prospect's local time zone, or a default zone |
| Max attempts | 3 | Per prospect |
| Retry interval | 120 minutes | After no-answer, busy, failed or voicemail |
| Voicemail | on | AI-written per prospect, or a fixed message you supply |
| Recurrence | none | `daily`, `weekly` or `monthly` |

Campaign statuses: `draft`, `scheduled`, `running`, `paused`, `completed`.

The engine runs every `CAMPAIGN_TICK_SECONDS`. On each tick it skips Do-Not-Call numbers, leads without a phone and leads who already responded or opted out; respects the concurrency limit, voice-minute quota and fraud limits; honours explicit callbacks requested by the prospect at the agreed time even outside the window; marks prospects `unreachable` after the last attempt; and completes the campaign with a summary notification.

A campaign will not launch without working telephony and an approved offering.

### When nobody answers

No-answer, busy, failed and voicemail all schedule the next attempt; the enrolment shows the time on the campaign page and the prospect is marked `unreachable` once attempts run out.

A call placed with **Call now**, outside any campaign, is retried too. It has no enrolment to count against, so the attempt number lives on the call: `CALL_RETRY_MINUTES` (default 120) and `CALL_MAX_ATTEMPTS` (default 3). Either way the retry is pushed forward to the next 09:00–18:00 weekday slot **in the prospect's own time zone** — a call two hours after an evening attempt would otherwise land at 3am — and the call page shows the scheduled time with a **Cancel retry** button.

Every guard that applies to a first call applies to a retry: Do-Not-Call, a prospect who has since responded, the concurrency limit, the voice-minute quota and the velocity limit.

### The voicemail

When an answering machine picks up and voicemail is enabled, the AI writes the message for that prospect rather than reading a template: who is calling, why — summarised from their own posted requirement — and the exact time of the next automatic attempt, or an invitation to call back when there is no attempt left.

It says it is an AI, speaks the call's language, and is forbidden from stating a phone number, email address, price, discount or deadline it was not given. A campaign may override it with a fixed message. If no AI provider is configured, a plain fallback message is used instead. The message is stored in the transcript marked `voicemail`, so what was said is always recoverable.

---

Monthly campaigns repeat in the next calendar month after a run finishes, on the original start day and local time in the campaign default time zone. Short months use their final day (January 31 -> February 28 -> March 31). Repeat runs never reset completed conversations, and responded prospects cannot be added to another campaign. Explicit callbacks remain attached to the requesting conversation.

## 15. Call-drop recovery

A prospect who answers an AI call and rings off after four seconds is not a
no-answer. They almost always hung up because an unexpected automated call felt
like spam — which is a problem context can fix. Before this existed such a call
was recorded as `no_answer` and consumed a retry, so the platform's strongest
signal was indistinguishable from nobody picking up.

**What happens.** The call is classified as `immediate_disconnect` when it
genuinely connected, the prospect never spoke, and it ended inside the threshold
(12 seconds by default, configurable per campaign). The enrolment stands down
instead of redialling, and one email goes out explaining who called, why this
prospect specifically, and that they can reply or name a time. If they answer,
the reply is classified and the workflow acts on it; if they do not, up to three
follow-ups go out a day apart inside the same email thread, and then it stops.

**What it will not do.** It never emails a prospect with no address, one who is
suppressed or on Do-Not-Call, one who already responded, or twice for the same
call. A refusal, an unsubscribe or a bounce ends every automated channel at once
and hands the lead back with the reason. Anything the classifier is less than
75% sure of goes to a person rather than being acted on.

**What the AI may say.** Recovery emails are written only from the tenant's
approved `BusinessProfile` — description, services, value propositions — and the
lead's own published requirement. A draft that mentions a price, percentage,
discount, guarantee or certification is discarded and a templated email built
purely from stored fields is sent instead. Follow-up nudges are not AI-written
at all.

**Callback times** are resolved in ordinary code rather than by the model, from
the prospect's own words anchored to when the reply arrived and to their
timezone — "call me Friday afternoon" becomes a real instant, and anything
vaguer produces no booking and an email asking for a time. The second call is
given the email exchange as context, so it opens by referring to what the
prospect wrote rather than starting cold.

### Setting it up

Recovery needs an email provider. Without one the workflow records
`email_provider_not_configured` and ordinary retry behaviour is unchanged, so
the platform is safe to run with these unset.

1. Add a sending domain in [Resend](https://resend.com) and verify its SPF and
   DKIM records. **Do not skip this** — cold email from an unverified domain
   goes to spam and the feature quietly does nothing.
2. Set `RESEND_API_KEY`, `RESEND_FROM_EMAIL` and `RESEND_FROM_NAME`.
3. Point a Resend webhook at `POST /api/v1/webhooks/email/inbound` and set
   `RESEND_WEBHOOK_SECRET` to its signing secret. The same endpoint takes
   prospect replies and delivery/bounce events. Requests without a valid Svix
   signature are refused unless `DEBUG=true`.
4. Tune the defaults in `.env` (`RECOVERY_*`) or per campaign under
   **When someone hangs up** in the campaign form.

| Setting | Default | What it does |
|---|---|---|
| `RECOVERY_ENABLED` | `true` | Master switch; campaigns may override |
| `RECOVERY_DISCONNECT_SECONDS` | `12` | Answered and gone within this, nothing said, is a drop |
| `RECOVERY_INITIAL_DELAY_MINUTES` | `2` | Wait before the first email |
| `RECOVERY_FOLLOWUP_HOURS` | `24` | Gap between follow-ups |
| `RECOVERY_MAX_FOLLOWUPS` | `3` | After these, the lead goes back to the user |
| `RECOVERY_REPLY_CONFIDENCE` | `0.75` | Below this, a human decides instead of the AI |

Progress is visible per lead under **Recovery & engagement**, with the full
email thread, what the AI made of each reply and how confident it was, and
manual controls to pause, cancel, send a follow-up now, write a reply, move the
callback or suppress the address. Workspace totals are at `GET /recovery/stats`,
which counts refusals, opt-outs and bounces alongside the wins.

## 16. Plans, quotas and entitlements

| Plan | Price / month | Leads / month | Voice minutes | Seats | Continuous discovery | Own Twilio |
|---|---|---|---|---|---|---|
| Free Trial | $0 (14 days) | 100 | 30 | 1 | — | — |
| Starter | $49 | 500 | 150 | 2 | — | — |
| Growth | $199 | 2,500 | 800 | 10 | ✅ | ✅ |
| Enterprise | $799 | 15,000 | 5,000 | 50 | ✅ | ✅ |

- Usage is metered monthly: leads created, voice seconds, AI requests, discovery runs (`GET /billing/subscription`).
- Expired trial → HTTP **402** until a plan is chosen. Suspended workspace or a product not subscribed → HTTP **403**.
- Without Stripe configured, paid plan changes return HTTP **503** and the UI disables checkout; the current plan and quotas stay unchanged.
- Only the workspace owner can change plans. With Stripe configured, `POST /billing/change-plan` returns a Checkout URL and `POST /billing/confirm` applies the plan after payment.

---

## 17. Roles, notifications and admin

**Roles**
- `owner` — full control of the workspace: billing, team, telephony, integrations.
- `member` — works leads, campaigns and calls.
- `platform_admin` — the separate admin console. Granted to emails in `PLATFORM_ADMIN_EMAILS` at registration.

Individual accounts are single-person workspaces, so the Team tab is hidden.

**Notifications** (bell in the app, polled every 30 seconds) cover offering approval, discovery runs, hot prospects, callbacks, campaigns, quotas, billing, account status, and marketplace activity (new matches, agent conversations and meeting decisions).

**Admin console** — platform overview; workspace list where an admin can change plan, suspend or reactivate, adjust quotas and extend trials; offering-approval queue; fraud flags with resolve; audit log.

---

## 18. CRM integration, webhooks and public API

Configured under **Settings → CRM & integrations** (owner only).

### HubSpot
Paste a private-app token. **Import contacts** pulls HubSpot contacts in as leads. Every prospect who turns interested is pushed back automatically, with the AI call summary attached as a note. Individual leads can also be pushed manually.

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

```python
import hashlib, hmac

def verify(secret: str, raw_body: bytes, header: str) -> bool:
    expected = "sha256=" + hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header)
```

**Send test event** delivers a sample so you can check the receiver. Works with Zapier, Make or any CRM.

### Public leads API
Generate a workspace API key (shown once; only a hash and a short prefix are stored). Send it in the `X-API-Key` header.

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

## 19. Security, privacy and fraud controls

**Security**
- Passwords hashed with bcrypt; sessions are HS256 JWTs (72 hours by default).
- Tenant secrets — Twilio credentials, HubSpot token, webhook secret — are Fernet-encrypted at rest. API keys are stored only as hashes.
- Strict tenant isolation: every query filters by workspace, and cross-workspace access returns 404. Marketplace records are visible only to the two workspaces in the match.
- Twilio webhooks require a valid `X-Twilio-Signature` (unsigned requests are accepted only with `DEBUG=true`).
- SSRF protection on every server-side fetch: private, loopback, link-local, reserved and multicast addresses are refused; responses are capped at 2 MB with a 15-second timeout.
- Security headers on every response (including `X-Frame-Options: DENY` and `Referrer-Policy: strict-origin-when-cross-origin`).
- Unhandled errors return a generic message; internals and provider responses are never exposed. The web app has an error boundary, so a screen error never leaves a blank page.
- Upload limits: 5 documents × 10 MB; 5,000 rows per import.
- Audit log of sensitive actions: sign-ins (including failed ones), registration, password changes, profile and product changes, plan changes, team changes, telephony and integration changes, API key rotation, lead imports, exports, bulk edits and deletions, calls placed, prospect handoffs, account deletions and admin actions.
- The API refuses to start in production with the default JWT secret.
- No secrets, `.env` files or databases have ever been committed (git history scanned).

**Privacy**
- A plain-language privacy notice is at `/privacy`, linked from sign-in, registration and Settings.
- Uploaded files are read once and not kept; only the extracted text is stored.
- An individual's profile is visible to companies only after they opt in, and never includes contact details.
- **Settings → Account → Delete account** (password + typing DELETE) calls `DELETE /auth/me`:
  - A workspace owner's deletion removes the login, CV or business text, profile, leads, campaigns, calls, matches, agent conversations, meetings, notifications and usage, and asks Twilio to delete the workspace's call recordings.
  - The other side of any match stops seeing the person immediately.
  - Audit entries keep the action but lose the email, IP and details.
  - An owner with team members must remove them first. A team member's deletion removes only their own login. Platform admins can't delete themselves from the app.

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

**Fraud and abuse controls** (flags go to the admin console)
- Disposable email domains at sign-up — blocked.
- Sign-ups from one IP in 24 hours: flagged at `SIGNUP_ALERT_PER_IP_PER_DAY` (10), blocked at `SIGNUP_BLOCK_PER_IP_PER_DAY` (50). Loopback addresses are ignored.
- More than 120 calls from one workspace in an hour — calling paused and flagged.
- `PLATFORM_CALL_ALLOWLIST` limits which numbers the platform's own Twilio account can ring.
- AI calling is locked until a workspace's offering is approved, and every call counts against the voice-minute quota.

**Compliance**
- Do-Not-Call list per workspace (Settings → Do-Not-Call); numbers are also added automatically when a prospect asks.
- The agent discloses that it is an AI and that the call may be recorded.

---

## 20. API reference

All routes are under `/api/v1`. Interactive documentation is at `/docs`. Routes need `Authorization: Bearer <token>` except register, login, health, Twilio webhooks (signature-checked) and the public API (`X-API-Key`).

| Group | Routes |
|---|---|
| System | `GET /health` |
| Auth | `POST /auth/register` · `POST /auth/login` · `POST /auth/refresh` · `POST /auth/logout` · `GET /auth/me` · `DELETE /auth/me` (body `{"password", "confirm": "DELETE"}`) |
| Sessions | `GET /auth/sessions` · `DELETE /auth/sessions/{id}` · `POST /auth/sessions/revoke-others` |
| Business / profile | `GET /business/profile` · `POST /business/analyze` · `PUT /business/profile` · `POST /business/request-review` · `PUT /business/products` |
| Discovery | `GET /discovery/sources` · `POST /discovery/run` · `GET /discovery/runs` · `GET /discovery/runs/{id}` |
| Leads | `GET /leads` (filters `q`, `status`, `origin`, `source`, `oppType`, `minFit`, `hot`, `hasPhone`, `runId`, `sort`) · `POST /leads` · `GET /leads/export.csv` / `GET /leads/export.xlsx` · `POST /leads/import/preview` · `POST /leads/import` · `GET/PATCH/DELETE /leads/{id}` · `POST /leads/bulk` · `POST /leads/{id}/rescore` · `POST /leads/{id}/approach` · `POST /leads/{id}/enrich` |
| Talent | `GET /talent/me` · `PUT /talent/me` · `POST /talent/search` |
| Matches | `POST /matches` · `GET /matches` · `GET /matches/{id}` · `POST /matches/{id}/sessions` · `POST /matches/{id}/sessions/{sid}/turn` · `POST /matches/{id}/sessions/{sid}/end` · `GET /matches/{id}/sessions/{sid}` · `POST /matches/{id}/meetings` |
| Meetings | `GET /meetings` (`upcoming`) · `POST /meetings/{id}/decision` |
| Saved segments | `GET/POST /lead-segments` and `PUT/DELETE /lead-segments/{id}` |
| Delivery history | `GET /integrations/deliveries` · `POST /integrations/deliveries/{id}/retry` |
| Enrichment queue | `GET/POST /enrichment` (progress and counts of contacts found, queue matching or selected leads, retry completed checks) |
| Contact discovery | `GET /enrichment/leads/{id}` (job, activity log, every contact found with evidence) · `POST /enrichment/leads/{id}/run` (optional `website`) · `POST /enrichment/contacts/{id}/accept` · `POST /enrichment/contacts/{id}/dismiss` |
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

## 21. Data model

| Table | Holds |
|---|---|
| `tenants` | Workspace, account type (`business` / `individual`), plan, trial end, products, quotas, telephony mode and encrypted credentials, integration settings |
| `users` | Email, bcrypt hash, role, language, last login, signup IP |
| `business_profiles` | Company or person details, services, value propositions, ideal customer, FAQs, search phrases, source documents, validation verdict |
| `talent_profiles` | An individual's marketplace profile and the `published` switch |
| `matches` | A company's interest in one person for one role, with status |
| `agent_sessions` | A company's conversation with a person's AI agent: transcript, summary, open points, next step |
| `meetings` | Proposed and confirmed meetings with a join link |
| `discovery_runs` | Criteria, sources, progress, counts, errors |
| `leads` | Contact and company fields, origin, source provenance, four-factor scores, evidence, status, interest score |
| `campaigns` | Settings listed in [Campaigns](#14-campaigns) |
| `campaign_leads` | Enrolment: status, attempts, next attempt, callback time, outcome, skip reason |
| `calls` | Direction, channel, status, transcript, recording, duration, agent outcome, AI analysis |
| `notifications` | In-app notifications per workspace |
| `audit_logs` | Who did what, when, from where |
| `usage_records` | Metered usage for quotas and billing |
| `fraud_flags` | Rule, severity, detail, resolution |
| `do_not_call` | Per-workspace blocked numbers |

All timestamps are timezone-aware UTC on both SQLite and PostgreSQL. The schema is owned by Alembic migrations in `backend/migrations`; the application applies pending migrations at startup. See [Operations](docs/OPERATIONS.md#schema-migrations).

---

## 22. Frontend

| Route | Screen |
|---|---|
| `/login`, `/register` | Sign in; create a company or individual account |
| `/privacy` | Privacy notice (public) |
| `/onboarding` | Describe the business or upload a CV, review what the AI understood, choose products; individuals choose whether companies can find them |
| `/dashboard` | Company overview, or the individual's Work Radar |
| `/discover` | Lead Discovery / Find Opportunities: criteria, sources, runs |
| `/leads`, `/leads/:id`, `/leads/import` | Lead or opportunity list, detail with score breakdown, CSV/XLSX import |
| `/talent` | Find People (companies) |
| `/matches`, `/matches/:id` | Conversations (companies) or Companies (individuals): agent chat, summary, meeting proposal |
| `/meetings` | Upcoming and past meetings for both sides |
| `/my-profile` | The individual's marketplace profile and visibility |
| `/campaigns`, `/campaigns/new`, `/campaigns/:id` | Campaign list, builder, live progress |
| `/calls`, `/calls/:id` | Call log, transcript, recording and AI analysis |
| `/test-call` | Live Call Demo with the AI agent in the browser |
| `/prospects` | Qualification Review: interested prospects ready for the team |
| `/analytics` | KPIs, funnel, daily activity, source performance, fit distribution, call outcomes, sentiment |
| `/plans` | Workspace & Billing: plans and usage |
| `/settings` | Tabs: Business profile · Calling · CRM & integrations · Team · Do-Not-Call · Account (including Delete account) |
| `/admin` | Admin console (platform admins only) |

Every screen is lazy-loaded and works at phone width. The interface is available in English, Hindi and Spanish.

Scripts: `npm run dev` · `npm run build` (typecheck + production build) · `npm run preview` · `npm run lint` (oxlint).

---

## 23. Mobile apps (Android / iOS)

The apps are the same React app inside Capacitor shells, so they always match the web UI.

- App name **KHOJ.AI**, app ID `com.aisalesagent.app`, Android scheme `https`.
- Android permissions: `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS`. iOS: microphone and speech-recognition usage descriptions (for browser test calls).

```bash
npm install                                     # Capacitor is a dependency; install it once

# Point the app at a backend the phone can reach, then copy the build into both projects
VITE_API_BASE_URL=http://<laptop-lan-ip>:8000/api/v1 npm run mobile:sync

npm run mobile:android   # Android Studio → Run, or Build → Build APK(s)
npm run mobile:ios       # macOS + Xcode only → Run
```

**`localhost` never works from a phone** — it means the phone itself. Use one of:

| Backend the phone talks to | `VITE_API_BASE_URL` | Also do |
|---|---|---|
| Laptop on the same Wi-Fi | `http://<laptop-lan-ip>:8000/api/v1` | Start uvicorn with `--host 0.0.0.0`, not `127.0.0.1` |
| Android emulator | `http://10.0.2.2:8000/api/v1` | `10.0.2.2` is how the emulator reaches its host |
| A tunnel or a deployment | `https://<host>/api/v1` | Nothing — https needs no exception |

The API's `CORS_ORIGINS` must include `https://localhost` (Android) and `capacitor://localhost` (iOS).

**Cleartext http.** The WebView serves the app from `https://localhost`, so a plain-http API is
mixed content and is blocked. `capacitor.config.ts` sets `android.allowMixedContent`, and
`app/src/main/res/xml/network_security_config.xml` permits cleartext only to `localhost` and
`10.0.2.2`. A laptop's LAN address cannot be expressed there — Android matches hostnames, not
address ranges — so it is covered by `app/src/debug/res/xml/`, which is compiled into **debug
builds only**. A release APK still refuses cleartext.

Re-run `npm run mobile:sync` after any web change, otherwise the native projects keep the old
bundle. The web assets live in `android/app/src/main/assets/public` and `ios/App/App/public`;
they are generated, so there is nothing to edit by hand.

---

## 24. Deployment

`render.yaml` provisions three things on Render (**New → Blueprint** → select the repo). Everything starts on the free plan, so no card is needed.

- **khoj-api** — the backend as a Docker service, health-checked at `/api/v1/health`, with a generated `JWT_SECRET` and `DEBUG=false`.
- **khoj-db** — managed PostgreSQL, wired to `DATABASE_URL`.
- **khoj-web** — the static web app with SPA rewrites.

After the first deploy:
1. On **khoj-api**, set `PUBLIC_BASE_URL` (its own URL), `FRONTEND_URL`, `CORS_ORIGINS` (web URL plus `https://localhost` and `capacitor://localhost`), `PLATFORM_ADMIN_EMAILS`, `PLATFORM_CALL_ALLOWLIST` and your keys.
2. On **khoj-web**, set `VITE_API_BASE_URL` to `https://<api host>/api/v1` and redeploy.
3. For live calls, point the Twilio number's webhooks at the deployed URL. ngrok is then unnecessary.
4. Once the submitted version is live, turn off auto-deploy on both services so later pushes can't change what reviewers see.

Free-plan notes: the API sleeps after about 15 idle minutes, so the first request afterwards takes up to a minute, and the campaign scheduler only runs while it is awake. Switch **khoj-api** to `starter` for always-on calling. Free PostgreSQL expires 30 days after creation.

Run a **single** API instance: the campaign scheduler and rate limiter live in-process (the Dockerfile starts one Uvicorn worker).

---

## 25. Testing and verification

```bash
# Frontend
npx tsc -b
npx vite build

# Backend imports and route registration
cd backend && .venv/Scripts/python -c "import app.main"
```

**Full-flow script** — [backend/scripts/smoke_flow.py](backend/scripts/smoke_flow.py) boots the backend in-process (`httpx.ASGITransport`, `RUN_SCHEDULER=false`) and exercises every route group with real AI. Point it at an empty, throwaway database; it refuses to run against one that already has users.

```bash
cd backend
SMOKE_DB=sqlite+aiosqlite:///./smoke.db PYTHONPATH=. .venv/Scripts/python scripts/smoke_flow.py
SMOKE_DB=postgresql://user:pass@host:5432/empty_db PYTHONPATH=. .venv/Scripts/python scripts/smoke_flow.py
```

A passing typecheck doesn't prove an LLM-backed flow works; run the script against a real key.

**Full-flow check on PostgreSQL 18 and SQLite (17 Sep 2026)**, with real AI and real public sources. The same script passed on both databases:
- **Company:** register, login, AI business analysis, manual lead, rescore, approach brief, CSV preview and import, export.
- **Discovery:** a live run on Hacker News and Remotive.
- **Browser call:** a test call with an AI turn, then end and analysis.
- **Company tools:** campaign create, patch and delete; Do-Not-Call; members; telephony status; analytics; notifications; plans; subscription; integrations; API key.
- **Marketplace:** an individual's CV analysis and publishing, AI-ranked company search, match, agent conversation and summary, meeting proposal and acceptance.
- **Account deletion:**
  - Wrong password and missing confirmation are refused.
  - The deleted person's token and login stop working.
  - The company then sees no matches, no meetings and an empty talent pool, with zero rows left in the marketplace tables.
  - No audit entry still names the person.
  - An owner with a teammate is refused; the teammate can delete their own login.
  - An admin can't self-delete.
  - A company deletion removes all its leads and calls.
- **Call allow-list:** an empty list allows any number, a listed number is allowed, an unlisted number is blocked, and workspaces using their own Twilio account are not limited.
- **Admin:** all admin views.

Also verified in a real browser: registration, business analysis, live discovery with source links, CSV import validation, a browser call classified hot with a follow-up email, the campaign refusing to launch without telephony, analytics, prospects and admin views, all three interfaces at 390 px, and a stranger registering with a real CV and being found by a company.

---

## 26. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Backend won't start | `DEBUG=false` requires a real `JWT_SECRET` |
| "Cannot reach the server" when signing in locally | On Windows `localhost` can resolve to IPv6 while the API listens on IPv4. Use `VITE_API_BASE_URL=/api/v1` in `.env.local` (dev proxy) and hard-reload the page |
| `ai_configured: false` | No AI key set, or the backend wasn't restarted after adding one |
| Discovery returns 0 leads | Keywords too narrow or minimum fit too high. Add `TAVILY_API_KEY` for LinkedIn/X and web sources |
| Discovered leads have no phone | Tenders, job posts and freelance projects rarely publish contacts. **Contact Discovery** on the lead page reads the company's own website (and asks Hunter for an email when `HUNTER_API_KEY` is set), or import your own list |
| Find People shows nobody | No individual has switched on **Let companies find me** yet |
| Campaign won't launch | Missing Twilio keys, `PUBLIC_BASE_URL` isn't public HTTPS, or the offering isn't approved |
| "This number is not on the platform's approved call list" | Add the number to `PLATFORM_CALL_ALLOWLIST`, or use your own Twilio account |
| Call fails instantly | Destination country not enabled in Twilio Geo permissions, or (trial) the number isn't verified |
| Browser test call can't hear you | Use Chrome and allow the microphone, or type. Server-side transcription needs `SARVAM_API_KEY` |
| Deployed app is slow on first click | The free API plan was asleep. Wait up to a minute, or use the `starter` plan |
| Mobile app can't reach the API | Build with a public `VITE_API_BASE_URL`, and include both Capacitor origins in `CORS_ORIGINS` |
| "Remove your team members first" when deleting | The workspace still has members. Remove them in Settings → Team |
| 401 / 402 / 429 errors | Session expired / trial ended / rate limit reached |
| Windows: every `git` command fails silently | Git's DLL folder is missing from PATH. Add `C:\Program Files\Git\mingw64\bin` to the user PATH and restart the IDE |

---

## Discovery source quality

Measured against live results on 18 September 2026, with a Microsoft 365
migration consultancy as the seller.

**LinkedIn and X (`social`).** Tavily's `include_domains` is a ranking
preference, not a filter: it returned YouTube, Medium and unrelated sites
alongside LinkedIn. The connector now enforces the domain list itself and keeps
only real posts — `/posts/`, `/feed/update/`, `/jobs/view/` and X `/status/`
URLs. Published `/pulse/` articles, `/learning/` courses, `/products/` pages and
bare profiles are dropped, because they are vendor marketing rather than someone
describing a need.

Even so, **buyer-intent posts are rare on this source**. Public web search
mostly surfaces companies advertising migration services. Of 104 posts scanned
in a live run, one became a lead — a Reddit thread where a company described
10–15 TB of on-premise file shares they needed to move. Tenders, job boards and
community forums remain the sources that carry real demand; LinkedIn and X are
worth keeping, but they are not where most leads will come from. LinkedIn offers
no public post-search API and scraping breaches its terms, so this is a ceiling
on the source, not a bug.

**Competitors are not prospects.** Qualification was rejecting genuine buyers in
one direction and accepting vendors in the other: a consultancy's "our SharePoint
migration experts can help you" page was scored as a Moderate Fit lead. The
qualification prompt now states that the author must describe a need of their own
and that a page offering the same service is never relevant, however closely the
wording matches. After the change, the same run kept the real buyer and rejected
the competitor.

Two limits to keep in mind when reading these numbers: the tuning was checked
over a handful of live runs, not a measured benchmark, and language-model
qualification varies between runs on the same input.

---

## The first live call

Placed on 19 September 2026 from a Twilio trial number to a verified Indian
mobile: 64 seconds, 7 turns, completed and analysed. The agent was called *Maya* at
the time and is now named **Rizzon** — the transcript below is left exactly as it was
spoken.

```
AGENT   : Good morning, this is Maya, an AI sales assistant calling on behalf of
          Northwind Cloud Services. I see you're interested in learning more about
          our migration services... Is now a good time to talk?
PROSPECT: It is.
AGENT   : What is driving this requirement right now?
PROSPECT: What about at TB file server, migration?        <- speech recognition
AGENT   : A typical 5 to 10 terabyte migration takes three to four weeks from
          kick-off to go-live. What timeline are you working towards?
PROSPECT: No, I'm interested in that project. And can we talk later after a week?
AGENT   : Sure, I'll schedule a call for Saturday, September 26th at 10:00 AM IST.
```

Recorded outcome: `callback`, interest 50 (warm), sentiment positive, next action
"Schedule the callback for Saturday, September 26th at 10:00 AM IST".

**What this proves.** The agent answered "how long does a migration take" with a
number taken from the workspace's approved FAQ rather than inventing one, and it
recognised "can we talk later after a week" as a callback, scheduled a concrete
time in the prospect's own time zone, and closed the call.

**What it exposed.**

*Speech recognition is the weak link.* "What about an 8TB file server migration"
came through as "What about at TB file server, migration?". Twilio `<Gather>`
speech recognition on Indian-accented English drops digits and units. The agent
coped, but qualification suffers when the transcript is wrong. Twilio's
speech model can be given hints, and Sarvam's own speech-to-text (already used
for browser conversations) would likely do better on Indian English — neither is
wired into the phone path yet.

*The agent claimed a recording that was not happening.* It said "I'll be
recording this call for quality purposes" while recording was off, because a
Twilio trial account refuses the `Record` parameter. Telling someone a call is
recorded when it is not is false, and the disclosure is a legal requirement in
many jurisdictions. The disclosure now tracks whether the call is genuinely being
recorded, and the agent is forbidden from volunteering the claim.

### Calling from a Twilio trial account

A trial refuses most optional call parameters with "trial accounts have limited
parameter access". Probed against the live account on 18 Sep 2026:

| Accepted | Refused |
|---|---|
| `To`, `From`, `Url`, `StatusCallback`, `StatusCallbackEvent` | `Method`, `StatusCallbackMethod`, `Timeout`, `Record`, `MachineDetection`, `MachineDetectionTimeout`, `RecordingStatusCallback`, `RecordingStatusCallbackMethod` |

A custom `Url` **is** allowed, so the AI agent can drive the conversation from
this application rather than Twilio's hosted templates. `place_call` tries the
full set, and on that specific refusal retries with the accepted subset and
remembers the finding. Paid accounts are unaffected.

Two features are lost on a trial, reported in `telephony_status().limitations`
rather than failing quietly: **call recording** and **voicemail detection** (so
voicemail counts as an answered call). The other omissions cost nothing —
Twilio's defaults for `Method` and `StatusCallbackMethod` are already POST, and
the ring timeout becomes 60 seconds instead of 25.

---

## Call agent behaviour

Two defects found by running the agent against a scripted prospect with the live
AI and Sarvam voice on 18 September 2026, both fixed:

**It re-introduced itself on every turn.** The opening-line specification lived
in the prompt's permanent RULES block, so the model received it on every turn and
dutifully repeated the whole greeting - name, company, recording notice and "is
now a good time?" - before each reply. A real prospect would have hung up. The
opening specification now belongs to the opening turn only, and the rules state
plainly that the introduction happens once.

**It kept qualifying after the prospect asked to buy.** When the prospect said
"can you send me details and set up a call next week", the agent asked who else
was involved in the decision. The handoff rule existed but sat among a dozen
others while the turn instruction told the model to keep qualifying. The handoff
rule is now first and marked as overriding the qualifying instructions, and the
reply instruction makes the model check for a buying signal before anything else.

After the fix the same conversation ends correctly: the agent confirms a person
will reach out, sets intent `interested`, the lead becomes `interested`, interest
scores 80 (hot), and the team is notified. Qualification also improved, because
it now has a coherent transcript to read rather than four repeated greetings.

---

## 27. Known limits and roadmap

- **No live phone call has been placed yet.** The Twilio flow is complete and signature-validated but awaits a phone number and a public URL.
- **Follow-up emails are drafted, not sent.** An email provider integration is next.
- **Contact enrichment.** Public tenders and job posts rarely include phone numbers. Contact Discovery reads the company's own site (plain HTML, no JavaScript rendering) and optionally asks Hunter for an email; direct personal contacts are found only where a site or Hunter ties them to the person. Next: extract buyer emails from tenders.
- **LinkedIn** has no public post-search API, and scraping violates its terms. LinkedIn and X posts are found through Tavily web search and X's official API only.
- **Scaling.** Scheduled jobs take a leased lock, so a second API instance is safe, but the work still runs on one instance at a time and rate limiting stays per instance. Moving the schedulers into their own worker is the next step — see [Operations](docs/OPERATIONS.md#running-more-than-one-instance).
- **Background delivery.** Events are stored before they are sent and retried with a growing wait (up to 7 attempts over 24 hours), so a restart or an endpoint that is down loses nothing. Sending still happens inside the API process; there is no separate worker.
- **Turn-by-turn speech.** Phone speech recognition uses Twilio `<Gather>`. Streaming audio with barge-in (Twilio Media Streams) is the next step.
- **Twilio trial.** Trial accounts can only call verified numbers and play a trial notice before each call.
- **Mobile.** Android and iOS projects are ready but not yet built on a device; iOS builds need a Mac with Xcode.

---

See [AGENTS.md](AGENTS.md) for coding conventions and [docs/SETUP.md](docs/SETUP.md) for the full setup walkthrough.
