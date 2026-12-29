# KHOJ.AI खोज.AI

**Your AI sales team, on web and mobile.** AI that finds real work for companies and people, calls to qualify it, and books the meeting.

**🖥️ Web app · 📱 Android · iOS · installable phone app: one React codebase, with the same account and data on every screen.**

### On the web

| | |
|:---:|:---:|
| <img src="docs/screenshots/web-01-overview.png" width="430" alt="Web overview with the journey tracker, key numbers and an activity chart"> | <img src="docs/screenshots/web-02-discovery.png" width="430" alt="Lead Discovery on the web with keywords, industries, locations and public sources"> |
| **Overview**: the journey, the numbers and what to do next | **Lead Discovery**: up to 12 public sources, with the AI's picks marked |
| <img src="docs/screenshots/web-03-leads.png" width="430" alt="Lead list on the web with fit scores, source links, contacts and status"> | <img src="docs/screenshots/web-04-practice-call-gujarati.png" width="430" alt="A practice call in Gujarati with the AI agent in the browser"> |
| **Lead Management**: scored, linked to the source, ready to filter and export | **Practice call in the browser**, here in Gujarati |
| <img src="docs/screenshots/web-05-call-result.png" width="430" alt="Call page with interest score 82, AI summary, key moments, qualification and a follow-up email draft"> | <img src="docs/screenshots/web-06-campaign.png" width="430" alt="Campaign builder with agent name, language, target regions and qualifying questions"> |
| **After the call**: score, summary, key moments, qualification and a follow-up email | **Campaign builder**: agent, language, regions and questions |

### On the phone

| | | |
|:---:|:---:|:---:|
| <img src="docs/screenshots/mobile-01-welcome.png" width="240" alt="Welcome screen explaining KHOJ.AI in six steps"> | <img src="docs/screenshots/mobile-02-journey.png" width="240" alt="Journey tracker showing what is done and what to do next"> | <img src="docs/screenshots/mobile-03-lead.png" width="240" alt="A hot lead with Test call and Call now with AI buttons"> |
| **What KHOJ does**, in one screen | **Your journey**: done, and what to do next | **A lead**: one tap to practise or call with AI |
| <img src="docs/screenshots/mobile-04-call-result.png" width="240" alt="Finished call with interest score 82, AI summary and next best action"> | <img src="docs/screenshots/mobile-05-qualification.png" width="240" alt="Need, budget, authority and timeline the AI learned on the call"> | <img src="docs/screenshots/mobile-06-hindi-menu.png" width="240" alt="The app menu in Hindi"> |
| **After the call**: interest score, summary, next step | **Qualification** the AI learned on the call | **हिन्दी** (also ગુજરાતી and Español) |

<sub>Screenshots of the real app with the repository's fictional sample data in [samples/](samples/); the three "Unnamed requester" rows in the lead list are public Freelancer.com posts. Web at 1440 px, taken 29–30 Dec 2026. Phone at 390 px, taken 15 Dec 2026.</sub>

## One product, on web and mobile

Every screen works on both, and a lead or call you open on one is there on the other. The web app suits work at a
desk: long lists, campaigns, analytics and settings. The phone suits everything in between: checking a lead,
practising a call, and picking up when a buyer wants to talk. The buyer needs no app at all, only a phone that rings.

```mermaid
flowchart LR
    W["Web app<br/>at the desk"] --> K["KHOJ.AI<br/>one account, one set of leads"]
    M["Phone app<br/>Android and iPhone"] --> K
    K -- "Call now, or a campaign" --> A["AI voice agent<br/>17 languages"]
    A -- "phone call in<br/>the buyer's language" --> B["Buyer's phone<br/>(no app needed)"]
    B -- "wants a person:<br/>your phone rings" --> T["You or your team"]
    B -- "agrees to a text" --> S["Booking link by SMS<br/>from your own SIM"]
```

### What the web app does

| Feature | Status |
|---|---|
| **Discovery at a glance:** keywords, industries, locations and every public source on one screen, with the AI's choice of sources explained | ✅ Built |
| **Bulk work on leads:** import up to 5,000 rows from CSV or Excel, search in plain words, save segments, export | ✅ Built |
| **Practice calls in the browser:** speak (Chrome) or type; the same agent, FAQs and analysis as a real call, no phone line needed | ✅ Built |
| **Campaigns:** choose the leads, language, regions, calling hours and questions, then follow progress live | ✅ Built. Automatic dialling ships paused |
| **Call review:** transcript, key moments, qualification, score and a follow-up email draft side by side | ✅ Built |
| **Analytics:** funnel, daily activity, source performance and call outcomes | ✅ Built |
| **CRM connections:** HubSpot, Zoho CRM, Pipedrive, signed webhooks and a public API | ✅ Built. The CRMs still need checking against real accounts |
| **Admin console:** approvals, workspaces, fraud flags and the audit log | ✅ Built |

### What the phone adds

| Feature | Status |
|---|---|
| **Microphone and speaker:** practise with your AI agent by voice and hear it answer in a natural Indian voice | ✅ Built |
| **Phone calls:** the AI agent calls the buyer's mobile in 17 languages, including 9 Indian languages | ✅ Built. One live call completed (19 Sep 2026) |
| **The owner's phone is the handover:** it rings when a buyer asks for a person; only pressing 1 connects them | ✅ Built, covered by tests; not yet tried on a live call |
| **The owner's own SIM sends the texts:** booking links go out from the owner's Android phone; a reply like "call me at 4" becomes a callback | ✅ Built, covered by tests (SMSGate) |
| **Installs from a link:** home-screen icon, full screen, every screen fits a phone, interface in English, Hindi, Gujarati and Spanish | ✅ Built |
| **Camera:** scan a visiting card, brochure, CV or newspaper tender and turn it into a lead or profile, read on the phone with Google ML Kit | 🔜 Next |
| **On-device AI:** on-device speech recognition for practice calls, and a small Gemma model on the phone's NPU (Google AI Edge) that sorts scanned cards and shared posts without uploading them | 🔜 Next |
| **Share to KHOJ:** share a post, link or forwarded tender from any app and get it scored as a lead | 🔜 Next |
| **Push alerts:** "a buyer said yes", with a Call back now button that opens the dialler | 🔜 Next |
| **Location (with permission):** "near me" leads in your state or city, and calling hours set from where you are | 🔜 Next |
| **Fingerprint or face unlock**, because the app holds leads and call recordings | 🔜 Next |

## Tech stack, web and mobile

| Layer | Web | Mobile |
|---|---|---|
| App | React 19, TypeScript, Vite, Tailwind CSS, React Router, Recharts, with every screen loaded on demand | The same code and screens: slide-out menu, layouts checked at 390 px, Noto Sans for Hindi and Gujarati script |
| How you get it | Any modern browser. `vercel.json` builds it for Vercel, or the backend serves it from its own address | **Add to Home Screen** on Android and iPhone (web app manifest), or the **Capacitor 7** Android and iOS projects, app ID `com.aisalesagent.app` |
| Voice | Microphone → Sarvam speech-to-text (`saaras:v3`, automatic language detection), or typing; Sarvam `bulbul:v3` natural Indian voices, the browser's own speech engine as fallback | The same, with the phone's built-in speech engine as fallback |
| Permissions | Microphone | Microphone (Android `RECORD_AUDIO`; iOS microphone and speech recognition). Next: camera, location, notifications |
| Next | — | Capacitor Camera, Push Notifications (FCM / APNs), Geolocation and biometric plugins; share target and share extension; Google ML Kit text recognition; Gemma through Google AI Edge |
| Backend (shared) | FastAPI, PostgreSQL, Groq / Gemini / OpenRouter with key rotation (a live call reply in about 1 s), Twilio Programmable Voice, SMSGate, Calendly, Resend | The same backend, account and data |

## Run it

**On the web.** Start the backend as in [Quick start](#10-quick-start), then from the project root:

```powershell
npm install
$env:VITE_API_BASE_URL = '/api/v1'; npm run dev
```

Open http://localhost:5173.

**On your phone**, from the same PC:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phone.ps1
```

Open the link it prints on your phone, then **Add to Home Screen** (iPhone: Safari → Share; Android: Chrome → menu).
KHOJ.AI then opens full screen with its own icon. For the native projects: `npm run mobile:sync`, then
`npm run mobile:android` (Android Studio) or `npm run mobile:ios` (Xcode on a Mac). Details in
[Mobile apps](#28-mobile-apps-android--ios).

The rest of this README is the full reference.

---

## What KHOJ.AI does

*Khoj* (खोज) means "search" in Hindi. KHOJ.AI works for both sides of the work market:

- **Companies** describe what they sell. KHOJ.AI finds public requirements, tenders and projects that match (always with the link to the original post), scores them, looks up missing contact details on the company's own website, and calls the prospect with a multilingual AI voice agent. A buyer who is interested is handed to the team, put through to a person live, or texted a link to book a meeting.
- **Individuals** (freelancers, consultants, job seekers) upload a CV or describe their skills. The AI finds matching freelance projects, contract roles, jobs and small tenders. If they choose to be visible, companies can find them, and their personal AI agent answers the company's questions first.
- **Platform admins** get a separate console for approvals, workspaces, fraud flags and the audit log.

One React codebase runs on **Web, Android and iOS** (Capacitor) against a multi-tenant FastAPI backend. Every lead, call, match and metric comes from real use. There is no seeded data and no simulated flow.

> Built for the Futurrizon Technologies hackathon by Parva and Jenil.

---

## Try it

<!-- Fill in after deployment: live URL and judge logins. -->
- **Live app:** added after deployment.
- **Judge logins:** company, individual and admin accounts are created by
  [backend/scripts/prepare_demo_accounts.py](backend/scripts/prepare_demo_accounts.py) and listed here before submission.
- Deploy and submission steps: **[docs/SUBMISSION.md](docs/SUBMISSION.md)**. Demo video script: [docs/VIDEO_DEMO.md](docs/VIDEO_DEMO.md).

**A 5-minute tour**

| As a… | Do this |
|---|---|
| Anyone | Press **Website walkthrough** in the top bar: a guided tour of the whole journey, in plain language |
| Company | **Lead Discovery** → Run discovery → open a lead: its fit score, the quoted evidence, the link to the original post and any contacts found on the company's website |
| Company | **Lead Management → Import** [samples/demo-leads-m365.csv](samples/demo-leads-m365.csv): 20 rows imported, 1 duplicate and 2 invalid rows, each with its reason |
| Company | Open a lead → **Test call in browser** → talk to the AI agent (try switching to Hindi) → **End** → the call page shows the summary, qualification, interest score and **key moments** |
| Company | Press **Ask KHOJ** (bottom right) and ask "how do I start a campaign?" in English, Hindi, Gujarati or Spanish |
| Company | **Find People** → describe a role → open a person → talk to their AI agent → propose a meeting |
| Individual | **My Profile** (built by AI from a CV) → **Find Opportunities** → **Companies** to see who wants to talk → accept a meeting |
| Admin | **Overview** → **Approvals** → **Fraud Flags** → **Audit Log** |

---

## Contents

1. [The journey at a glance](#1-the-journey-at-a-glance)
2. [Project status](#2-project-status)
3. [Three interfaces](#3-three-interfaces)
4. [How it works, step by step](#4-how-it-works-step-by-step)
5. [Behind the scenes: the workflows](#5-behind-the-scenes-the-workflows)
6. [Features](#6-features)
7. [Guidance inside the app](#7-guidance-inside-the-app)
8. [Architecture and tech stack](#8-architecture-and-tech-stack)
9. [Repository layout](#9-repository-layout)
10. [Quick start](#10-quick-start)
11. [Configuration reference](#11-configuration-reference)
12. [API keys: what each unlocks and where to get it](#12-api-keys-what-each-unlocks-and-where-to-get-it)
13. [Lead discovery](#13-lead-discovery)
14. [Lead scoring and source transparency](#14-lead-scoring-and-source-transparency)
15. [Contact discovery](#15-contact-discovery)
16. [Talent marketplace](#16-talent-marketplace)
17. [AI voice calling](#17-ai-voice-calling)
18. [Campaigns](#18-campaigns)
19. [Missed-call follow-up](#19-missed-call-follow-up)
20. [Call-drop recovery](#20-call-drop-recovery)
21. [Plans, quotas and entitlements](#21-plans-quotas-and-entitlements)
22. [Roles, notifications and admin](#22-roles-notifications-and-admin)
23. [CRM integration, webhooks and public API](#23-crm-integration-webhooks-and-public-api)
24. [Security, privacy and fraud controls](#24-security-privacy-and-fraud-controls)
25. [API reference](#25-api-reference)
26. [Data model](#26-data-model)
27. [Frontend](#27-frontend)
28. [Mobile apps (Android / iOS)](#28-mobile-apps-android--ios)
29. [Deployment](#29-deployment)
30. [Testing and verification](#30-testing-and-verification)
31. [Troubleshooting](#31-troubleshooting)
32. [Known limits and roadmap](#32-known-limits-and-roadmap)
33. [Field notes](#field-notes): discovery source quality, the first live call, call agent behaviour

---

## 1. The journey at a glance

KHOJ.AI takes a company from *"here is what we sell"* to *"a buyer wants to talk to us"*. The same six stages
appear in the guided tour and on the Overview page's journey tracker: **find → check → practise → call → review → follow up**.

```mermaid
flowchart TD
    A["Sign up<br/>14-day free trial"] --> B["Describe the business<br/>website, documents or a few lines"]
    B --> C["AI reads it<br/>services, ideal buyer, FAQs, search phrases"]
    C --> D{"Is the offering<br/>suitable for AI selling?"}
    D -- "yes" --> F
    D -- "unclear" --> E["A platform admin reviews it"] --> F
    D -- "no" --> X["AI calling stays locked<br/>(lead discovery still works)"]
    F["1 · FIND buyers<br/>public sources, CSV/Excel import, CRM"] --> G["2 · CHECK leads<br/>fit score, quoted evidence, contacts"]
    G --> H["3 · PRACTISE<br/>talk to the AI agent in the browser"]
    H --> I["4 · CALL<br/>AI voice agent, 17 languages,<br/>inside the prospect's calling hours"]
    I --> J["5 · REVIEW<br/>transcript, key moments,<br/>qualification, interest score"]
    J --> K["6 · FOLLOW UP<br/>team handoff, CRM, retries,<br/>email, booking link by text"]
    K -. "continuous discovery<br/>finds the next buyers" .-> F
```

| Stage | What you do | What KHOJ.AI does | What keeps it honest |
|---|---|---|---|
| Set up | Give a website, documents or a description | Writes the services, ideal buyer, FAQs and the phrases buyers use | Everything is editable. The voice agent may only state facts from the approved FAQs |
| Approval | Nothing | Judges whether the offering is suitable for AI selling | Unclear cases go to a platform admin. AI calling stays locked until approved |
| Find | Run discovery, import a list or connect a CRM | Searches up to 12 public sources, qualifies each post with AI and scores it | Every lead links to its original post. Contact details are kept only when they appear in the post, on the company's website or come from Hunter |
| Check | Review the leads | Explains every score with quoted evidence and finds missing contacts | A contact the page does not tie to the company stays a candidate for review |
| Practise | Talk to the agent in the browser | Uses the same agent, FAQs and analysis as a real call | No phone line needed |
| Call | Start a campaign or press **Call now** | Calls in the prospect's language and local calling hours, and switches language mid-call | Says it is an AI and whether the call is recorded. Do-Not-Call is honoured the moment someone asks |
| Review | Open the call | Transcript, key moments, need, budget, decision-maker, timeline, interest score, next step | Key moments come from what the call recorded, not from a later guess |
| Follow up | Approve, or let it run | Hands interested buyers to the team, HubSpot, Zoho, Pipedrive and webhooks; retries missed calls; emails after a hang-up; texts a booking link | Do-Not-Call and email suppression are checked before any contact leaves. A person can approve AI-written emails first |

**For an individual** (freelancer, consultant, job seeker):

```mermaid
flowchart LR
    A["Register as an individual"] --> B["Upload a CV or<br/>describe your skills"]
    B --> C["AI writes your profile<br/>headline, skills, availability"]
    C --> D["Find Opportunities<br/>projects, jobs, tenders"]
    C --> E{"Let companies<br/>find me?"}
    E -- "on" --> F["A company talks to<br/>your AI agent first"]
    F --> G["You read the summary<br/>and accept or decline a meeting"]
```

**For a platform admin:** approve or reject offerings in **Approvals**, review **Fraud Flags**, manage **Workspaces**
(plan, quotas, suspension) and read the **Audit Log**.

---

## 2. Project status

| Area | Status |
|---|---|
| Registration, workspaces, trial, roles | ✅ Working |
| Three separate interfaces (company, individual, admin), on web and phone | ✅ Working, checked in a browser at desktop and phone width |
| AI understanding of a company website, documents or a person's CV | ✅ Working |
| Offering validation + admin approval queue | ✅ Working |
| Lead and opportunity discovery from public sources | ✅ Working with no extra keys. Every lead links to its original post |
| AI choosing where this seller's buyers post (buyer channels) | ✅ Working |
| Explainable scoring and qualification, per-workspace score weights | ✅ Working |
| Plain-language lead search ("hot leads in Texas with a phone") and saved segments | ✅ Working |
| Contact discovery (company website, optional Hunter) | ✅ Working. Only missing fields are filled, each with its evidence |
| Market intelligence (tech stack, hiring, funding, competitors) | ✅ Working. Observed signals are marked observed; the rest are marked inferred |
| CSV / XLSX import with mapping, dedupe, validation | ✅ Working (re-checked 15 Oct 2026 with [samples/demo-leads-m365.csv](samples/demo-leads-m365.csv)) |
| Lead time zones | ✅ US, Canadian and Australian leads are placed in their own state's zone, not the country's first one (fixed 15 Oct 2026) |
| Browser test call → transcript → AI analysis | ✅ Working: summary, qualification, interest score, follow-up email draft |
| Guided tour, journey tracker, Ask KHOJ, key moments on a call | ✅ Working, checked in a browser at desktop and 390 px and in Hindi |
| AI key chaining (several keys per provider, fast and quality orders) | ✅ Verified with real Groq, Gemini, OpenRouter, Sarvam and Tavily keys (14–15 Oct 2026): replies in about 0.6–1.2 s |
| Talent marketplace: AI-ranked people search, conversations with a person's AI agent, meetings | ✅ Working end to end with two real accounts |
| Privacy notice and self-service account deletion | ✅ Working. Deletion verified to remove the person from the other side's view |
| PostgreSQL | ✅ Full flow verified on PostgreSQL 18 (every route group, real AI) as well as SQLite |
| **Real phone calls (Twilio)** | ✅ **Live call placed and completed (19 Sep 2026)**: 64 seconds, 7 turns, outbound to a verified number on a Twilio trial. See [The first live call](#the-first-live-call). A trial account also needs a phone number and a balance to keep calling |
| The agent says it is an AI in its first words | ✅ Checked in code on every call, not left to the prompt. With the check in place, all 68 first lines produced with the real AI in the 17 call languages said so (30 Dec 2026) |
| Indian-language natural voices (Sarvam) | ✅ Verified live: the key returns real synthesised audio |
| Campaign engine (windows, retries, voicemail, recurrence) | ✅ Built. Refuses to launch without telephony, as intended. Automatic dialling ships paused (`AUTOMATIC_CALLS_PAUSED=true`) |
| Changing language during a call | ⚠️ Built and covered by tests with mocked providers. Not yet tried on a real phone call. See [Changing language during a call](#changing-language-during-a-call) |
| Calls the prospect can interrupt (Twilio Conversation Relay, English and Hindi) | ⚠️ Built and covered by tests that play Twilio's side. Off by default, not yet tried on a real phone call. See [How a phone call works](#how-a-phone-call-works) |
| Live transfer to a person, booking link by SMS (SMSGate + Calendly), missed-call follow-up | ⚠️ Built and covered by automated tests. Not yet confirmed on a live phone call |
| Call-drop recovery emails, email approval queue | ⚠️ Built. Emails to prospects need a verified sending domain in Resend |
| HubSpot, Zoho CRM, Pipedrive, signed webhooks, public API | ✅ Built, with a durable delivery queue (stored, retried with backoff, outcome shown in Settings). The CRMs still need checking against real portals |
| LinkedIn / X / web discovery (Tavily) | ✅ Verified live. Yield is low — see [Discovery source quality](#discovery-source-quality) |
| Stripe checkout | ⚠️ Integrated. Needs `STRIPE_SECRET_KEY`; without it paid plan changes are blocked (or set `MANUAL_BILLING=true`) |
| Phone apps | ✅ Home-screen app on iPhone and Android from a link (`scripts/phone.ps1`): checked through a public tunnel at iPhone size on 15 Oct 2026 — sign-in, every main page within the screen width, installable with the KHOJ.AI icon. ⚠️ Native Capacitor projects sync on Windows but have not been built on a device; the APK needs Android Studio and iOS needs a Mac |
| Automated tests | ✅ About 800 backend tests (`python -m unittest discover -s tests`) plus a TypeScript check and production build |

---

## 3. Three interfaces

The same app shows a different console depending on who signs in, on the web and on the phone alike: a sidebar on a
wide screen, a slide-out menu on a phone.

| Interface | Who | Menu |
|---|---|---|
| **Company** | A business account (a team workspace) | **Discovery:** Overview · Lead Discovery — **Pipeline:** Lead Management · Qualification Review · Campaigns — **Talent:** Find People · Conversations · Meetings — **Voice engine:** Voice Agents · Call Outcomes · Live Call Demo · Email Approvals — **Analytics:** Performance Analytics · CRM & Integrations — **Admin:** Workspace & Billing · Settings |
| **Individual** | A freelancer, consultant or job seeker | Overview · Find Opportunities · Opportunities · Companies · Meetings · Voice Agents · Call Outcomes · Live Call Demo · My Profile · Workspace & Billing · Settings |
| **Admin** | Emails listed in `PLATFORM_ADMIN_EMAILS` | Overview · Workspaces · Approvals · Fraud Flags · Audit Log |

On every page the top bar has search, the interface language (English, हिन्दी, ગુજરાતી, Español), **Website
walkthrough**, notifications and sign-out, and an **Ask KHOJ** help button sits in the corner.

The account type is chosen at registration. Every AI prompt adapts to it: a company's discovery looks for B2B buyers, while an individual's looks for projects and roles that one person can win.

---

## 4. How it works, step by step

**Company journey**

| # | Step | Implementation |
|---|---|---|
| 1 | Register and start a free trial | `POST /auth/register` creates a workspace on a 14-day trial with quotas |
| 2 | Describe the business | Onboarding: same-domain website crawl, document upload (PDF, DOCX, TXT, MD, CSV, XLSX), free-text description → `POST /business/analyze`, or a manual setup (`POST /business/manual`) |
| 3 | AI researches the business | The LLM extracts services, value propositions, ideal customer, buyer-intent search phrases and call FAQs, and picks the public sites this seller's buyers use (`POST /business/channels`). Everything is editable |
| 4 | Choose Lead Generation, AI Calling, or both | `PUT /business/products`, plus plans and billing |
| 5 | Validate the offering | AI suitability verdict `approved` / `rejected` / `needs_review`, with an admin approval queue. AI calling stays locked until approved |
| 6 | Find buyers | Discovery: connectors → keyword pre-filter → LLM qualification (strict no-invention rules) → scoring → dedupe. Or import a CSV/XLSX, import from a CRM, or post leads to the public API |
| 7 | Check the leads | Filters, plain-language search, saved segments, score breakdown with evidence, market intelligence, contact discovery, bulk actions, export |
| 8 | Practise | **Live Call Demo**: a browser call with the same agent, FAQs and analysis, no phone needed |
| 9 | Call | Campaigns with calling windows in each prospect's time zone, or a single **Call now**. Live transfer to a person, booking link by text |
| 10 | Review | Call page: transcript, recording, key moments, post-call analysis (qualification, interest score, sentiment, next step, follow-up email draft) |
| 11 | Follow up | Interested prospects go to the team, the CRM and webhooks. Missed calls are retried inside calling hours with one email and one text; a prospect who hangs up within seconds gets a recovery email |
| 12 | Hire people | Find People → talk to a person's AI agent → propose a meeting |

**Individual journey**

1. Register as an individual. A brand name is optional.
2. Upload a CV, link a portfolio or describe your skills. The AI writes a headline like "Data Engineer — Python, Snowflake, 8 years", plus skills, experience and availability.
3. Choose whether companies can find you (**Let companies find me**). You can change it any time in My Profile.
4. **Find Opportunities** searches freelance platforms, job boards and tenders for work that fits you, each labelled as a project, job, tender or post.
5. When a company is interested, it talks to your AI agent first. You see the conversation and its summary under **Companies**, then accept or decline the meeting.

---

## 5. Behind the scenes: the workflows

Across every workflow one rule holds: **ordinary code decides, the AI only phrases.** Scores are summed in code,
language switches, consent, transfers and callback times are decided by code, and the AI is never the only thing
standing between a prospect and an unwanted call or email.

**Finding a lead**

```mermaid
flowchart LR
    P["Business profile<br/>+ buyer channels"] --> Q["Search terms and<br/>buyer-intent phrases"]
    Q --> S["Sources: tenders, job boards,<br/>freelance sites, communities,<br/>LinkedIn / X / web via Tavily"]
    S --> F["Keyword pre-filter"]
    F --> L["AI qualification<br/>facts from the post only"]
    L --> SC["Fit score 0–100<br/>with quoted evidence"]
    SC --> D["Dedupe, save with<br/>the source link"]
    D --> C["Contact discovery<br/>company website, Hunter"]
```

**A phone call, turn by turn**

```mermaid
flowchart TD
    S["Prospect answers"] --> G["Agent greets once, says it is an AI<br/>and whether the call is recorded"]
    G --> L["Listen → answer from the approved FAQs only<br/>(a claim guard drops anything unapproved)"]
    L --> Q{"What did the<br/>prospect say?"}
    Q -- "carries on" --> L
    Q -- "speaks or asks for<br/>another language" --> LS["Switch language,<br/>keep the conversation"] --> L
    Q -- "interested" --> HOT["Interested: team notified,<br/>CRM and webhooks updated"]
    Q -- "wants a person" --> P{"Is someone taking<br/>transfers now?"}
    P -- "yes" --> T["Live transfer: their phone rings first,<br/>pressing 1 connects the prospect"]
    P -- "no" --> SMS["Offer a booking link by text,<br/>or arrange a call back"]
    Q -- "call me later" --> CB["Callback booked in<br/>the prospect's time zone"]
    Q -- "not interested / stop" --> END["Close politely;<br/>Do-Not-Call if asked"]
```

**After the call**

```mermaid
flowchart TD
    E["Call ends"] --> A["AI analysis: need, budget, decision-maker,<br/>timeline, interest score, summary, next step"]
    E --> O{"How did it end?"}
    O -- "no answer, busy,<br/>unreachable" --> R["Retry inside calling hours<br/>+ at most one email and one text"]
    O -- "hung up within seconds" --> RE["Call-drop recovery email<br/>(a person can approve it first)"]
    O -- "asked for a person,<br/>agreed to a text" --> B["Booking link by SMS<br/>→ Calendly confirms the booking"]
    O -- "interested" --> H["Handed to the team:<br/>HubSpot / Zoho / Pipedrive / webhook"]
    O -- "asked not to be called" --> DNC["Do-Not-Call list"]
```

**How AI requests stay fast and keep working**

```mermaid
flowchart LR
    W["Someone is waiting<br/>(a live call reply, Ask KHOJ)"] --> FAST["Fast order<br/>quickest models first"]
    B["Background work<br/>(qualification, scoring, analysis)"] --> QUAL["Quality order<br/>strongest models first"]
    FAST --> K["Each provider's keys take turns.<br/>A rate-limited key rests a minute,<br/>a refused key half an hour,<br/>and the next key or provider answers"]
    QUAL --> K
```

Both orders are set in `backend/.env` (`AI_FAST_PROVIDER_ORDER`, `AI_PROVIDER_ORDER`), and Sarvam and Tavily keys
take turns the same way. See [Key chaining](#11-configuration-reference).

---

## 6. Features

**Understanding a company or a person**
- Crawls up to 6 same-domain pages of a website, plus up to 5 uploaded documents (10 MB each).
- Companies: services, value propositions, ideal customer, FAQs and buyer-intent search phrases.
- Individuals: professional headline, skills, role titles, experience, availability, rate and locations.
- Picks the public sources and websites this seller's buyers actually use (a Gujarat manufacturer's buyers post on GeM, not on the EU tender feed).
- Scores how suitable an offering is for AI selling and sends unclear cases to an admin.

**Lead and opportunity generation**
- 12 discovery sources, 6 of which need no key. See [Lead discovery](#13-lead-discovery).
- Relevance pre-filter, then LLM qualification that may only use facts present in the source.
- Four-factor explainable fit score, exact-quote evidence and AI reasoning on every lead; each workspace can change the weights.
- Each discovered opportunity is labelled `tender`, `project`, `job` or `post`, with a filter.
- Plain-language search in any language ("interested leads in Gujarat with a phone") turned into the list's filters, and saved segments.
- Import from CSV/XLSX (up to 5,000 rows) with automatic column mapping, dedupe and phone validation; export to CSV or Excel.
- Per-lead actions: rescore, an AI brief on how to approach (a first-person pitch for individuals), contact discovery.

**Contact discovery**
- Finds the company's official website, reads its public contact pages and decides from page evidence whether each email or phone belongs to the company, to the lead's own person or to somebody else.
- Optionally asks Hunter for an email when the site has none. Only empty fields are filled; every value keeps its evidence. See [Contact discovery](#15-contact-discovery).

**Market intelligence**
- Every lead can carry a technology-stack estimate, hiring and funding signals, and the competitors likely to be bidding for the same work.
- Observed signals (read from the prospect's own site, job boards or news) are marked observed with their links; the rest are marked inferred, and the UI says which is which.

**Talent marketplace**
- Individuals publish a profile only if they opt in. Email and phone are never shown to companies.
- Companies describe a role; people are ranked by AI on skills, experience and availability.
- A company talks to the person's AI agent, which answers only from that person's profile, then gets a summary with open points and a suggested next step.
- Meeting proposals with a video-call link; the individual accepts or declines.

**AI calling**
- Outbound and inbound phone calls through Twilio, in 17 languages, with natural Indian-language voices from Sarvam.
- Changes language mid-call when the prospect asks or clearly switches, keeping the whole conversation.
- Browser test calls (microphone or typed) using the same agent, FAQs and analysis as real calls.
- **Live transfer** to a person who is taking transfers: their phone rings first and only pressing 1 connects the prospect, so their voicemail can never take the call.
- **Booking link by text**: a prospect who asks for a person can agree to receive an SMS link to a Calendly page; the booking is confirmed through Calendly before anything says "booked".
- **Unanswered calls are retried automatically**, never in the middle of the prospect's night, and anyone can cancel a scheduled retry.
- **Voicemail is written by the AI for each prospect**: who is calling, why, and when the next attempt is. It says it is an AI and may not state a number, price or deadline it was not given.
- A claim guard drops any sentence that states something the workspace has not approved, and the call page shows what it stopped.
- Post-call analysis: need, budget, decision-maker and timeline; interest level and score; sentiment; summary; next step; follow-up email draft.
- Compliance: the agent says it is an AI and whether the call is recorded, and adds the number to Do-Not-Call the moment someone asks. That it is an AI is checked in code before the first line is spoken (`services/ai_disclosure.py`): when the line does not clearly say so, one sentence is added in the call's language.

**Campaigns and follow-up**
- Time-zone-aware calling windows, attempts and retry interval, concurrency limits, recurrence.
- Auto-enrolment of newly discovered leads above a fit threshold.
- Missed-call follow-up: at most one retry, one email and one text per failed call, and SMS replies such as "call me tomorrow at 4" become a scheduled callback.
- Call-drop recovery: a prospect who hangs up within seconds gets an explanatory email instead of another call.
- **Email Approvals**: AI-written emails can wait for a person to approve them.
- Interested prospects are handed to the team, pushed to the CRM and announced by webhook.

**Speed and reliability**
- Key chaining for the AI providers, Sarvam and Tavily: several keys used in turn, a limited key rests while the next answers.
- A fast order for work someone is waiting on (a live call reply answers in about a second) and a quality order for everything else.
- Background work, webhook and CRM deliveries, emails and texts are queued in the database and retried, so a restart loses nothing and a retry never contacts a prospect twice.

**Guidance for first-time users** — guided tour, journey tracker, Ask KHOJ and key moments. See [Guidance inside the app](#7-guidance-inside-the-app).

**Platform**
- Multi-tenant workspaces, roles, team members, notifications, analytics.
- Plans, quotas and usage metering (leads, voice minutes, AI requests, discovery runs).
- Audit log, rule-based fraud detection, Do-Not-Call list, email suppression list, rate limits, encrypted secrets.
- Privacy notice and self-service account deletion.
- Interface in English, हिन्दी, ગુજરાતી and Español, with the switcher on desktop and inside the phone drawer. A high-contrast "terminal" design that works at phone width.

---

## 7. Guidance inside the app

Four features help a first-time, non-technical user understand the product without reading this file.

**Guided tour** — on a first visit the app says in one sentence what it is for and shows the whole journey
(find → check → practise → call → review → follow up) as an animated strip. The tour then dims the page and
lights one menu item at a time, gliding between them, with a card saying what that stage does, what you do there
and what it earns you, plus Skip / Back / Next. It then lights the Overview page's shortcut buttons (Discover
leads, Import leads, New campaign; any the workspace doesn't show are skipped). It ends on an action ("Find my
first buyers"). Freelancers get their own shorter version. It is remembered per user in the browser and can be
replayed from **Website walkthrough** in the top bar. Movement is plain CSS and stops for reduced-motion users
(`lib/tour.ts`, `components/shell/GuidedTour.tsx`).

**Journey tracker** — the Overview page keeps the tour's journey as a strip lit from the workspace's own data
(`GET /analytics/journey`): leads found, leads checked, practice calls, phone calls, conversations, buyers who
said yes. "Do this next" names the first stage still to do — or, when AI calling is locked, what unlocks it
(plan, approval, phone line) — and **Show me** lights the button for it, the way the tour does
(`components/shared/JourneyTracker.tsx`).

**Ask KHOJ** — a help button on every page. Ask "how do I…?" in your own words and language; the answer comes
only from the written help guide in `services/help_guide.py` (`POST /help/ask`). The AI picks the guide topic and
phrases it in the person's language; which page opens and which button **Show me** lights up comes from the
topic, never from the AI, and the AI is told truthfully whether calling is locked and why. An answer that comes
back in the wrong script is asked again of the stronger models, and otherwise the written English guide is shown
and labelled as such. With no AI key the question is matched to a topic by its words.

**Key moments on a call** — a finished call's page shows a timeline marking where the buyer pushed back,
showed interest, asked for a callback or a person, switched language, and where KHOJ stopped the agent saying
something unapproved. Choosing one jumps to those lines and says which of the agent's rules it followed. Every
moment comes from what the live call recorded on its transcript lines (the agent's objection flag and the
outcome it decided on that line), not from a later guess (`lib/moments.ts`).

---

## 8. Architecture and tech stack

```
React 19 + Vite + Tailwind (web)  ──┐
Capacitor Android / iOS shells   ──┼──►  FastAPI  ──►  PostgreSQL (Supabase in production, SQLite locally)
                                   │       │
                                   │       ├─ LLM: Groq / Gemini / OpenRouter / OpenAI, key chaining,
                                   │       │   a fast order and a quality order
                                   │       ├─ Speech: Sarvam (STT + natural Indian-language TTS), keys in turn
                                   │       ├─ Telephony: Twilio (calls, transfer, voicemail, recordings, webhooks)
                                   │       ├─ Discovery: EU TED, UK Contracts Finder, Freelancer.com, Remotive,
                                   │       │   Jobicy, Hacker News (keyless); Reddit, LinkedIn/X and web via
                                   │       │   Tavily, X API, SAM.gov (keyed)
                                   │       ├─ Contacts: company-website scraper, Hunter (optional)
                                   │       ├─ Messaging: Resend (email), SMSGate (SMS), Calendly (booking)
                                   │       ├─ Marketplace: AI ranking, per-person AI agents, meetings (Jitsi links)
                                   │       ├─ CRM: HubSpot, Zoho CRM, Pipedrive, HMAC-signed webhooks, public API
                                   │       └─ Scheduler: campaign engine, follow-ups, outboxes, continuous discovery
Twilio  ──── webhooks (answer / turn / status / recording / transfer / inbound) ────►
Resend, SMSGate ──── signed webhooks (email replies and bounces, SMS replies) ────►
```

| Layer | Technology |
|---|---|
| Frontend | React 19.2, TypeScript 6.0, Vite 8, Tailwind CSS 3.4, react-router 7, Recharts 3, lucide-react |
| Design | Space Grotesk, Inter and JetBrains Mono (Noto Sans for Devanagari and Gujarati); square corners, hard offset shadows, high-contrast palette |
| Mobile | Capacitor 7 (Android + iOS shells around the web build) |
| API | FastAPI 0.115, Pydantic 2, Uvicorn |
| Database | SQLAlchemy 2 (async) with Alembic migrations: SQLite via aiosqlite locally, PostgreSQL via asyncpg in production |
| Auth and security | PyJWT (HS256) with refresh sessions, bcrypt, cryptography (Fernet) |
| AI | Groq, Google Gemini, OpenRouter or OpenAI, with key chaining and fast/quality provider orders |
| Voice | Twilio Programmable Voice; Sarvam AI (`saaras:v3` STT, `bulbul:v3` TTS) |
| Scheduling | APScheduler 3 with `tzdata` for IANA time zones; leased job locks; durable background jobs |
| Parsing | BeautifulSoup, pypdf, python-docx, openpyxl |
| Hosting | Vercel (web), Railway (API, Docker), Supabase (PostgreSQL). A Render blueprint is kept as an alternative |

---

## 9. Repository layout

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
│   │   ├── services/            discovery: connectors, discovery, buyer_channels, targeting, scoring, tavily
│   │   │                        contacts: contact_discovery, website_finder, contact_scraper, hunter, safe_fetch
│   │   │                        calling: voice_agent, call_opening, ai_disclosure, claim_guard, language_switch, handoff,
│   │   │                        telephony, campaign_engine, call_analysis, voice_service (Sarvam)
│   │   │                        follow-up: followup, booking, calendly, sms_gateway, sms_outbox, recovery,
│   │   │                        recovery_email, reply_classifier, email/ (provider), email_outbox
│   │   │                        AI: gemini_service (LLM router), key_pool (key chaining), help_guide (Ask KHOJ)
│   │   │                        platform: business_analyzer, persona, talent, crm, integrations, delivery,
│   │   │                        jobs, scheduler, market_intel, timezones, phones, languages, documents
│   │   ├── routers/             auth, business, discovery, leads, lead_segments, enrichment, campaigns, calls,
│   │   │                        voice, talent, booking, recovery, ask, analytics, workspace, notifications,
│   │   │                        billing, admin, integrations, cron, twilio_webhooks, voice_relay, email_webhooks, sms_webhooks
│   │   └── prompts/             one .txt per AI task (analysis, qualification, call agent, call analysis,
│   │                            recovery email, reply classification, smart search, Ask KHOJ, talent agent…)
│   ├── migrations/              Alembic revisions, applied on startup
│   ├── tests/                   about 800 unittest tests, each on a scratch database
│   ├── scripts/                 prepare_demo_accounts, smoke_flow, migrate, register_sms_webhook…
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example             every setting, with comments
├── src/
│   ├── lib/                     api client, auth + route guards, persona, types, i18n (en/hi/gu/es),
│   │                            tour (guided tour steps), guide (Show me), moments (key moments)
│   ├── components/ui/           Badge, Button, Card, Common, Drawer, Field, Modal, ScoreRing
│   ├── components/shell/        AppLayout (three consoles, top bar, phone drawer), GuidedTour, AskKhoj, ErrorBoundary
│   ├── components/shared/       JourneyTracker, CallMoments, TransferSwitch, ContactDiscovery, BookingPanel,
│   │                            FollowupPanel, RecoveryPanel, CrmConnections, SavedLeadSegments, …
│   ├── screens/                 one file per page (see Frontend)
│   └── App.tsx                  routes, all screens lazy-loaded
├── android/  ios/               Capacitor native projects
├── docs/                        SETUP, DEPLOYMENT, OPERATIONS, LEAD_WORKFLOWS, SUBMISSION, VIDEO_DEMO
├── samples/                     sample brochure and company profile, sample and demo lead CSVs
├── scripts/set-key.ps1          safe .env key editor (Windows)
├── scripts/phone.ps1            run the app on a phone from this PC through a tunnel
├── capacitor.config.ts
├── vercel.json                  web build on Vercel
├── render.yaml                  alternative Render blueprint
└── AGENTS.md                    conventions for contributors and AI coding agents
```

---

## 10. Quick start

For a click-by-click walkthrough with direct links, see **[docs/SETUP.md](docs/SETUP.md)**.

### Prerequisites
- Node.js 18+ — https://nodejs.org/en/download
- Python 3.11+ (3.13 is used in Docker) — https://www.python.org/downloads/
- Git — https://git-scm.com/downloads
- At least one AI key. Groq (https://console.groq.com/keys) is free and was the fastest when measured; OpenRouter and Gemini also work

### Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt        # macOS/Linux: .venv/bin/pip
cp .env.example .env
```

Set at least `JWT_SECRET`, `PLATFORM_ADMIN_EMAILS` and one AI key in `backend/.env`. For a local server also set
`RUN_SCHEDULER=false` and `IN_PROCESS_WORK=true`, so work started from the screen (a discovery run, a call's
analysis) runs straight away without the background scheduler. Then:

```bash
.venv/Scripts/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: http://127.0.0.1:8000/api/v1/health
- Interactive API docs: http://127.0.0.1:8000/docs

**Never point a local `.env` at a production database.** The backend applies migrations on startup through
`DIRECT_DATABASE_URL` (or `DATABASE_URL`), so leave both on a local SQLite file.

### Frontend

From the project root, in a second terminal:

```bash
npm install
echo VITE_API_BASE_URL=/api/v1 > .env.local   # use the dev proxy (recommended, avoids CORS and IPv6 issues)
npm run dev                                    # http://localhost:5173
```

On Windows PowerShell, `$env:VITE_API_BASE_URL = '/api/v1'; npm run dev` does the same for one session.
The Vite dev server forwards `/api` to `http://127.0.0.1:8000`. Without it, the app calls `http://localhost:8000/api/v1` directly.

### Adding keys safely (Windows)

Keys belong only in `backend/.env`, which git ignores. Never commit them.

```bash
powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 TAVILY_API_KEY tvly-xxxxx
powershell -ExecutionPolicy Bypass -File scripts/set-key.ps1 -List     # shows set/empty, masks secrets
```

Several keys for one provider go on one line, separated by commas (`GROQ_API_KEYS=key1,key2,key3`). Restart the
backend after changing keys.

### First run
1. Register at http://localhost:5173/register as a **Company**. The guided tour starts; it can be replayed from **Website walkthrough**.
2. Onboarding: give a website, a description or documents. A ready-made sample is [samples/Cloudwise-M365-Services-Brochure.docx](samples/Cloudwise-M365-Services-Brochure.docx).
3. Review what the AI understood. Correct anything wrong, especially the FAQs: the voice agent may only state facts from them.
4. If the offering shows "needs review": in a private window register with an email listed in `PLATFORM_ADMIN_EMAILS`, open **Approvals** and approve it. AI calling unlocks.
5. **Lead Discovery** → Run discovery (about a minute). Every lead links to its original public post.
6. **Lead Management → Import** with [samples/demo-leads-m365.csv](samples/demo-leads-m365.csv) (23 rows: 20 import, 1 duplicate and 2 invalid rows show the checks) or the smaller [samples/sample-leads.csv](samples/sample-leads.csv). Their phone numbers are in ranges reserved for fiction and their emails are on `example.com`, so nothing can reach a real person.
7. Open a lead → **Test call in browser**. Speak (Chrome) or type, then **End** to see the transcript, key moments, qualification, interest score and follow-up email.
8. In a private window, register as an **Individual** with a CV and switch on **Let companies find me**. Back in the company account, **Find People** finds that person.
9. For real phone calls: Twilio keys, a public HTTPS `PUBLIC_BASE_URL` (a cloudflared or ngrok tunnel locally), and `AUTOMATIC_CALLS_PAUSED=false` for campaigns. See [The first live call](#the-first-live-call).

---

## 11. Configuration reference

All variables are read by `backend/app/config.py`. **Every setting, with its default and an explanation, is in [backend/.env.example](backend/.env.example)**; the main ones are below. Names are case-insensitive.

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
| `CONVERSATION_RELAY_ENABLED` | `false` | `true` holds English and Hindi calls over Twilio Conversation Relay, so the prospect can interrupt. Every other language, and a session that fails, uses `<Gather>`. See [How a phone call works](#how-a-phone-call-works) |
| `TAVILY_API_KEY` | empty | LinkedIn/X posts and web search sources. Several keys, comma-separated, are used in turn; one whose monthly searches are used up rests while the next answers |
| `REDDIT_CLIENT_ID` / `REDDIT_CLIENT_SECRET` | empty | Reddit source (OAuth) |
| `X_BEARER_TOKEN` | empty | X official recent-search API |
| `SAM_GOV_API_KEY` | empty | US government tenders |
| `DISCOVERY_INTERVAL_HOURS` | `6` | Continuous discovery interval on the Growth plan (Trial re-scans daily, Starter every 12 hours, Enterprise every 2) |
| `STRIPE_SECRET_KEY` | empty | Stripe Checkout. Without it, paid plan changes are blocked |
| `BILLING_CURRENCY` | `usd` | Checkout currency |
| `RUN_SCHEDULER` | `true` | Campaign engine, follow-ups, outboxes and continuous discovery. Set `false` in tests. Ticks take a leased lock, so several instances are safe |
| `IN_PROCESS_WORK` | follows `RUN_SCHEDULER` | Run work the moment it is asked for, in this process (a discovery run, a call's analysis). Set `true` on a local server with `RUN_SCHEDULER=false` |
| `CRON_SECRET` | empty | Secret the `/cron/*` endpoints require, for a host without an in-process scheduler. Empty switches them off |
| `CAMPAIGN_TICK_SECONDS` | `30` | How often the campaign engine runs |
| `MAX_CONCURRENT_CALLS_PER_TENANT` | `3` | Simultaneous calls per workspace |
| `AUTOMATIC_CALLS_PAUSED` | `true` | Stops every automatic dialler (campaigns, retries, callbacks, booking follow-ups); **Call now** still works. Set `false` once telephony is ready |
| `CALL_RETRY_MINUTES` / `CALL_MAX_ATTEMPTS` | `120` / `3` | Retries for a one-off **Call now** |
| `DIRECT_DATABASE_URL` | empty | Non-pooled URL used for migrations (Supabase); falls back to `DATABASE_URL`. **Never set it to a production database on a local machine** |
| `MANUAL_BILLING` | `false` | Without Stripe: paid plan changes apply immediately and are billed by invoice |

**Contacts, email, texts and follow-up**

| Variable | Default | Purpose |
|---|---|---|
| `HUNTER_API_KEY` | empty | Optional email lookup in [contact discovery](#15-contact-discovery) |
| `CONTACT_DISCOVERY_ON_SAVE` | `true` | Look for contacts automatically when a lead is saved without an email or phone |
| `CONTACT_SCRAPE_MAX_PAGES` / `CONTACT_SCRAPE_CACHE_HOURS` | `6` / `24` | Pages read per company website, and how long a site's result is reused |
| `RESEND_API_KEY` / `RESEND_FROM_EMAIL` / `RESEND_FROM_NAME` / `RESEND_REPLY_TO` / `RESEND_WEBHOOK_SECRET` | empty | Email for call-drop recovery and missed-call follow-up; the webhook secret verifies replies and bounces |
| `SMSGATE_*`, `CALENDLY_*`, `BOOKING_*` | off | Booking link by text — see [Booking link by text](#17-ai-voice-calling) |
| `FOLLOWUP_*` | on, 09:00–19:00 Asia/Kolkata | [Missed-call follow-up](#19-missed-call-follow-up) |
| `RECOVERY_*` | on | [Call-drop recovery](#20-call-drop-recovery) |

**Frontend**

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000/api/v1` | API base URL, baked in at build time. Use `/api/v1` locally with the dev proxy; a full `https://…/api/v1` URL for deployed and mobile builds |

---

## 12. API keys: what each unlocks and where to get it

| Key | Unlocks | Where to get it | Free tier |
|---|---|---|---|
| Groq / Gemini / OpenRouter / OpenAI | **Required (at least one).** Profile analysis, qualification, ranking, all AI agents, call analysis. Several keys per provider are used in turn | https://console.groq.com/keys · https://aistudio.google.com/apikey · https://openrouter.ai/keys | Yes |
| Twilio SID, token, number | Real outbound and inbound calls, voicemail, recordings | https://www.twilio.com/try-twilio | Trial credit; verified numbers only |
| `PUBLIC_BASE_URL` via a tunnel | Lets Twilio reach a local backend (not needed once deployed) | cloudflared (no sign-up) or https://dashboard.ngrok.com/signup | Yes |
| Sarvam | Natural Indian-language voices; microphone transcription in browser test calls | https://dashboard.sarvam.ai | Yes |
| Tavily | LinkedIn and X public posts, web and buyer-site search, finding a company's website, funding news | https://app.tavily.com | 1,000 searches a month per key; several keys are used in turn |
| Hunter | Optional email lookup in contact discovery | https://hunter.io/api-keys | Free plan |
| Reddit | Reddit communities | https://www.reddit.com/prefs/apps (app type **script**) | Yes |
| SAM.gov | US government tenders | https://sam.gov → Account Details → API key | Yes |
| X bearer token | X official recent search | https://developer.x.com | Search needs a paid tier |
| Stripe | Paid plan checkout | https://dashboard.stripe.com/test/apikeys | Test mode |
| HubSpot private-app token | CRM import and push. **Entered in the app** (Settings → CRM & integrations), not in `.env` | https://app.hubspot.com → Settings → Integrations → Private Apps (scopes `crm.objects.contacts.read`, `crm.objects.contacts.write`) | Free CRM |
| Zoho CRM / Pipedrive | CRM import and push. **Entered in the app** (Settings → CRM & integrations) | Zoho API console · Pipedrive personal API token | Free trials |
| Resend | Call-drop recovery and missed-call emails | https://resend.com/api-keys | Free tier. Emailing prospects needs a verified domain |
| SMSGate | Booking links and follow-up texts, sent from your own Android phone | https://sms-gate.app | Free (your phone and SIM) |
| Calendly | The booking page and confirming a booking | https://calendly.com/integrations/api_webhooks (personal access token) | Free plan |

`GET /api/v1/health` reports `ai_configured`, `speech_configured` and `telephony_configured`.

---

## 13. Lead discovery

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
| Buyer sites the AI picked for your business | Web | `TAVILY_API_KEY` | phrase |
| X / Twitter official API | Social | `X_BEARER_TOKEN` | keyword |
| SAM.gov | Government tenders | `SAM_GOV_API_KEY` | keyword |

**Keyword** sources receive short service or skill terms. **Phrase** sources receive buyer-intent sentences ("looking for a freelance React developer"), because web search handles natural language well. Sources whose key is missing are shown as unavailable in the source picker. `GET /discovery/sources` returns the list with availability.

**Buyer channels.** During onboarding the AI reads the business profile and picks the sources this seller's buyers actually use, plus specific public websites for its market; the "buyer sites" source then searches there (`services/buyer_channels.py`).

Runs execute in the background; poll `GET /discovery/runs/{id}`. Completed runs raise a `discovery.completed` notification and webhook. Every plan discovers continuously, more often on bigger plans: Trial daily, Starter every 12 hours, Growth every `DISCOVERY_INTERVAL_HOURS` (6), Enterprise every 2 hours (`GET /discovery/schedule`). Web searches go through `services/tavily.py`, which takes turns across several Tavily keys.

---

## 14. Lead scoring and source transparency

**Fit score** — the LLM rates three dimensions from 0 to 100; freshness is computed from the post date; the weighted total is computed in code so it always matches its parts.

| Factor | Weight | Source |
|---|---|---|
| Buying intent | 35% | LLM, with quoted evidence |
| Fits who you serve | 30% | LLM, against the company's ideal customer or the person's skills |
| Urgency | 20% | LLM |
| Freshness | 15% | Post age: ≤2 days 100 · ≤7 85 · ≤14 70 · ≤30 50 · ≤60 30 · older 15 · unknown 50 |

Fit labels: **Excellent** ≥ 85 · **Strong** ≥ 70 · **Moderate** ≥ 50 · **Weak** below 50.

Each workspace can change the four weights (`GET/PUT/DELETE /workspace/scoring`); the defaults are shown above.

**Source transparency** — contact details are stored only when they literally appear in the source post or on the company's public website. Each lead records its `source_platform`, `source_url`, `source_posted_at`, and a `field_sources` map saying where every field came from: `source_post`, `company_website:<page>`, `hunter_api:<domain>`, `customer_import`, `customer_api`, `crm` or `user`. See [Contact discovery](#15-contact-discovery).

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

## 15. Contact discovery

Tenders, job posts and freelance projects rarely publish a phone number. Contact discovery fills a lead's missing
email and phone after the lead was found, one lead at a time (`services/contact_discovery.py`):

1. **Find the company's official website** — from the lead itself, from the domain of a company email address,
   from a free company directory, or by web search (Tavily).
2. **Read its public contact pages** with the Website Contact Scraper (`services/contact_scraper.py`): up to
   `CONTACT_SCRAPE_MAX_PAGES` pages, robots.txt obeyed, every redirect checked, and pages behind a login or a
   CAPTCHA reported as blocked rather than worked around.
3. **Decide whose each contact is** — the company's, the lead's own person's, or somebody else's — from what the
   page shows, never from a hunch.
4. **Ask Hunter** for an email if one is still missing (optional, `HUNTER_API_KEY`, with Hunter's own confidence
   threshold `HUNTER_MIN_SCORE`).
5. **Say plainly what happened**, with every step in the lead's activity log.

Only empty fields are ever filled. Each value records where it came from in `field_sources`
(`company_website:<page>`, `hunter_api:<domain>`) and keeps its evidence; a contact the page does not tie to the
company stays a candidate that a person accepts or dismisses. Discovery runs automatically for a lead saved without
an email or phone (`CONTACT_DISCOVERY_ON_SAVE`), from **Find missing contacts** on a lead, or for many leads at once
from the enrichment queue. Finding a contact never starts outreach: campaigns do not auto-enrol a phone that came
from enrichment.

---

## 16. Talent marketplace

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

## 17. AI voice calling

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

**Calls the prospect can interrupt (Twilio Conversation Relay)** — off by default. With
`CONVERSATION_RELAY_ENABLED=true`, `/voice/answer` and `/voice/inbound` hand an English or Hindi call to one
WebSocket, `/twilio/voice/relay/{call_id}`, instead of asking for one webhook per utterance:

- The prospect can talk over the agent. Only the words they heard stay in the transcript, so the agent does not
  believe it said the rest, and a "yes" to a booking offer that was cut off is not consent. The greeting (it says this
  is an AI and that the call may be recorded) and closing lines cannot be interrupted.
- A reply is sent sentence by sentence, each checked by the claim guard first. The model still writes the whole reply
  before the first sentence is sent.
- Twilio sends nothing while the caller is quiet, so the backend counts: 8 seconds after the agent should have
  finished speaking it asks once, then says goodbye. Twilio does not say when the caller starts talking either, so an
  answer that runs longer than that without a pause can be talked over once.
- Every other rule is the same code as the `<Gather>` path (`services/call_turns.py`): voicemail, language changes,
  booking consent, the turn limit. One check has nothing to go on here: Twilio sends no confidence score on this path,
  so `SPEECH_MIN_CONFIDENCE` does not apply.
- `<Gather>` remains the fallback. A call in any other language uses it, and so does the rest of a call that changes to
  one, whose session fails, or whose live transfer nobody took. The voice is then Sarvam's or Polly's; on Conversation
  Relay it is Twilio's own default for the language.

Covered by tests that play Twilio's side of the WebSocket (`tests/test_voice_relay.py`). **Not yet tried on a real
call.** For the first one:

1. In the Twilio Console, open Voice → Settings → Privacy & Security and accept the Predictive and Generative AI/ML
   Features Addendum. Conversation Relay does not work without it. Check Twilio's price for it too.
2. Run the backend at a public `https://` address (Railway, or `scripts/phone.ps1` for a tunnel) and set
   `PUBLIC_BASE_URL` to exactly that address: the WebSocket signature is checked against it.
3. Put your own phone in `PLATFORM_CALL_ALLOWLIST`, set `CONVERSATION_RELAY_ENABLED=true` and restart the backend.
4. Add yourself as a lead with English as the language, and press **Call now**.
5. Try four things: talk over the agent, stay quiet for ten seconds, say "Hindi mein baat karein", ask for a discount.
   Then read the transcript on the call page.
6. If the agent carries on but cannot be interrupted, the session failed and the call fell back to `<Gather>`. The
   backend log says why: `Refused a relay socket` (our side) or `Conversation Relay stopped (… error 64xxx …)` (Twilio's).

Set `CONVERSATION_RELAY_ENABLED=false` and restart to go back.

**Asking for a person** — set a handoff number under Settings -> Calling and a prospect who asks to speak to
someone is transferred there with TwiML `<Dial>` while still on the line, but only while that person is taking
transfers: a switch in the "Call now" dialog and on a live call (and Settings), plus optional hours. The person's phone rings first and they
hear who is waiting and why; only pressing 1 connects the prospect, so their own voicemail can never take the
call. If nobody does, Twilio hands the call back (`/twilio/voice/transfer/result`) and the agent returns to
arrange a call back — the prospect is never dropped. One transfer per call; each step is recorded in the
transcript (`services/handoff.py`). Leave the number empty, or switch transfers off, and the agent says a
colleague will be in touch instead.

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

## 18. Campaigns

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

A campaign will not launch without working telephony and an approved offering. Automatic dialling also ships
paused (`AUTOMATIC_CALLS_PAUSED=true`): set it to `false` when the telephony account is ready.

### When nobody answers

No-answer, busy, failed and voicemail all schedule the next attempt; the enrolment shows the time on the campaign page and the prospect is marked `unreachable` once attempts run out.

A call placed with **Call now**, outside any campaign, is retried too. It has no enrolment to count against, so the attempt number lives on the call: `CALL_RETRY_MINUTES` (default 120) and `CALL_MAX_ATTEMPTS` (default 3). Either way the retry is pushed forward to the next 09:00–18:00 weekday slot **in the prospect's own time zone** — a call two hours after an evening attempt would otherwise land at 3am — and the call page shows the scheduled time with a **Cancel retry** button.

Every guard that applies to a first call applies to a retry: Do-Not-Call, a prospect who has since responded, the concurrency limit, the voice-minute quota and the velocity limit.

### The voicemail

When an answering machine picks up and voicemail is enabled, the AI writes the message for that prospect rather than reading a template: who is calling, why — summarised from their own posted requirement — and the exact time of the next automatic attempt, or an invitation to call back when there is no attempt left.

It says it is an AI (checked in code, like the first line of a call), speaks the call's language, and is forbidden from stating a phone number, email address, price, discount or deadline it was not given. A campaign may override it with a fixed message, which is played exactly as written, so say in it that the caller is an AI. If no AI provider is configured, a plain fallback message is used instead. The message is stored in the transcript marked `voicemail`, so what was said is always recoverable.

### Recurring campaigns

Monthly campaigns repeat in the next calendar month after a run finishes, on the original start day and local time in the campaign default time zone. Short months use their final day (January 31 -> February 28 -> March 31). Repeat runs never reset completed conversations, and responded prospects cannot be added to another campaign. Explicit callbacks remain attached to the requesting conversation.

---

## 19. Missed-call follow-up

One place (`services/followup.py`) decides what happens after an outbound call that did not reach the prospect,
so a single failed call produces at most one retry, one email and one text, however often the provider repeats
its webhook.

- **What the call achieved** is judged apart from the provider's status: "completed", a long duration or a
  "hello?" is not a conversation.
- **Retries:** busy after 15 minutes, no answer after 30, unreachable after 60 — only inside the calling hours
  (`FOLLOWUP_CALL_WINDOW_START` to `FOLLOWUP_CALL_WINDOW_END`, default 09:00–19:00 in `FOLLOWUP_TIMEZONE`, default
  Asia/Kolkata) and at most `FOLLOWUP_MAX_ATTEMPTS_PER_DAY` automatic calls per lead per local day. Voicemail keeps
  the campaign's own retry policy.
- **One email and one text** say who called and why (`FOLLOWUP_EMAIL_ENABLED`, `FOLLOWUP_SMS_ENABLED`).
- **Replies by text** arrive through the gateway phone's signed webhook. Each is matched to exactly one lead or
  ignored, read into a fixed structure (rules first, then optionally the AI filling the same structure), and only
  code acts on it: "call me tomorrow at 4" becomes a callback, and a time outside calling hours gets an alternative.
- Every lead has a **contact plan** showing the latest outcome and any callback, with cancel and reschedule on the
  lead page (`GET /leads/{id}/followup`).

Automatic dialling of every kind ships paused (`AUTOMATIC_CALLS_PAUSED=true`); **Call now** still works. Set it to
`false` once the telephony account is ready. While paused, retries and callbacks overdue by more than
`FOLLOWUP_STALE_AFTER_MINUTES` are expired, so resuming never fires a backlog in one burst.

---

## 20. Call-drop recovery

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

**Email approvals.** A campaign can require a person to approve each AI-written recovery email. The sequence then waits in **Email Approvals** (`/approvals`) with its clock stopped, so no follow-up is sent on top of an email the prospect has not received, and resumes the moment the draft is approved.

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

---

## 21. Plans, quotas and entitlements

| Plan | Price / month | Leads / month | Voice minutes | Seats | Continuous discovery | Own Twilio |
|---|---|---|---|---|---|---|
| Free Trial | $0 (14 days) | 100 | 30 | 1 | daily | — |
| Starter | $49 | 500 | 150 | 2 | every 12 h | — |
| Growth | $199 | 2,500 | 800 | 10 | every 6 h | ✅ |
| Enterprise | $799 | 15,000 | 5,000 | 50 | every 2 h | ✅ |

- Usage is metered monthly: leads created, voice seconds, AI requests, discovery runs (`GET /billing/subscription`).
- Expired trial → HTTP **402** until a plan is chosen. Suspended workspace or a product not subscribed → HTTP **403**.
- Without Stripe configured, paid plan changes return HTTP **503** and the UI disables checkout; the current plan and quotas stay unchanged.
- Only the workspace owner can change plans. With Stripe configured, `POST /billing/change-plan` returns a Checkout URL and `POST /billing/confirm` applies the plan after payment.

---

## 22. Roles, notifications and admin

**Roles**
- `owner` — full control of the workspace: billing, team, telephony, integrations.
- `member` — works leads, campaigns and calls.
- `platform_admin` — the separate admin console. Granted to emails in `PLATFORM_ADMIN_EMAILS` at registration.

Individual accounts are single-person workspaces, so the Team tab is hidden.

**Notifications** (bell in the app, polled every 30 seconds) cover offering approval, discovery runs, hot prospects, callbacks, campaigns, quotas, billing, account status, and marketplace activity (new matches, agent conversations and meeting decisions).

**Admin console** — platform overview; workspace list where an admin can change plan, suspend or reactivate, adjust quotas and extend trials; offering-approval queue; fraud flags with resolve; audit log. Its API also lists users, campaigns (which an admin can pause), lead quality, voice agents and recovery activity.

---

## 23. CRM integration, webhooks and public API

Configured under **Settings → CRM & integrations** (owner only).

### HubSpot, Zoho CRM and Pipedrive
**HubSpot:** paste a private-app token. **Import contacts** pulls HubSpot contacts in as leads. Every prospect who turns interested is pushed back automatically, with the AI call summary attached as a note. Individual leads can also be pushed manually.

**Zoho CRM and Pipedrive** connect under the same tab (`PUT /integrations/crm/zoho`, `PUT /integrations/crm/pipedrive`), with their credentials stored encrypted. Each can import its contacts as leads and receive a lead pushed from KHOJ.AI (`POST /integrations/crm/{provider}/push/{lead_id}`). Every delivery is queued and retried, and its outcome is listed under **Delivery history**.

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

## 24. Security, privacy and fraud controls

**Security**
- Passwords hashed with bcrypt. Access tokens are short-lived HS256 JWTs (60 minutes) renewed from a refresh session that lasts up to 30 days and ends after 7 idle days; refresh tokens are stored only as hashes, and each device's session can be revoked.
- Tenant secrets — Twilio credentials, HubSpot token, Zoho and Pipedrive credentials, webhook secret — are Fernet-encrypted at rest. API keys are stored only as hashes.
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
- Email suppression list: refusals, unsubscribes and bounces are never emailed again. Both lists are checked before any call, email or text leaves the system.
- The agent discloses that it is an AI and that the call may be recorded.

---

## 25. API reference

All routes are under `/api/v1`. Interactive documentation is at `/docs`. Routes need `Authorization: Bearer <token>`
except register, login, refresh, health, the public booking page, provider webhooks (each signature-checked) and the
public API (`X-API-Key`).

| Group | Routes |
|---|---|
| System | `GET /health` |
| Auth | `POST /auth/register` · `POST /auth/login` · `POST /auth/refresh` · `POST /auth/logout` · `GET /auth/me` · `DELETE /auth/me` (body `{"password", "confirm": "DELETE"}`) |
| Sessions | `GET /auth/sessions` · `DELETE /auth/sessions/{id}` · `POST /auth/sessions/revoke-others` |
| Business / profile | `GET /business/profile` · `POST /business/analyze` · `POST /business/manual` · `PUT /business/profile` · `POST /business/channels` · `POST /business/request-review` · `PUT /business/products` |
| Discovery | `GET /discovery/sources` · `POST /discovery/run` · `GET /discovery/schedule` · `GET /discovery/runs` · `GET /discovery/runs/{id}` |
| Leads | `GET /leads` (filters `q`, `status`, `origin`, `source`, `oppType`, `minFit`, `hot`, `hasPhone`, `runId`, `sort`) · `POST /leads/smart-search` · `POST /leads` · `GET /leads/export.{csv,xlsx}` · `POST /leads/import/preview` · `POST /leads/import` · `GET/PATCH/DELETE /leads/{id}` · `POST /leads/bulk` · `POST /leads/{id}/rescore` · `POST /leads/{id}/approach` · `POST /leads/{id}/enrich` · `GET /leads/{id}/followup` · `POST /leads/{id}/followup/cancel` · `POST /leads/{id}/followup/reschedule` |
| Saved segments | `GET/POST /lead-segments` · `PUT/DELETE /lead-segments/{id}` |
| Contact discovery | `GET/POST /enrichment` (queue and progress) · `GET /enrichment/leads/{id}` (job, activity log, every contact found with evidence) · `POST /enrichment/leads/{id}/run` (optional `website`) · `POST /enrichment/contacts/{id}/accept` · `POST /enrichment/contacts/{id}/dismiss` |
| Talent | `GET /talent/me` · `PUT /talent/me` · `POST /talent/search` |
| Matches | `POST /matches` · `GET /matches` · `GET /matches/{id}` · `POST /matches/{id}/sessions` · `POST /matches/{id}/sessions/{sid}/turn` · `POST /matches/{id}/sessions/{sid}/end` · `GET /matches/{id}/sessions/{sid}` · `POST /matches/{id}/meetings` |
| Meetings | `GET /meetings` (`upcoming`) · `POST /meetings/{id}/decision` |
| Campaigns | `GET /campaigns` · `POST /campaigns` · `GET/PATCH/DELETE /campaigns/{id}` · `POST /campaigns/{id}/leads` · `DELETE /campaigns/{id}/leads/{lead_id}` · `POST /campaigns/{id}/launch` · `/pause` · `/resume` · `/repeat` |
| Calls | `GET /calls/languages` · `GET /calls` · `GET /calls/outcomes` · `GET /calls/{id}` · `GET /calls/{id}/recording` · `POST /calls/{id}/analyze` · `POST /calls/{id}/cancel-retry` · `POST /calls/dial` |
| Browser calls | `GET /voice/status` · `POST /voice/sessions` · `POST /voice/sessions/{id}/turn` · `POST /voice/sessions/{id}/end` |
| Booking links | `GET/PUT /bookings/settings` · `POST /bookings/settings/test-sms` · `GET /bookings/gateway` · `GET /bookings/meetings` · `GET /bookings/leads/{id}` · `GET /bookings/calls/{id}` · `GET /bookings/sms/{id}` · `POST /bookings/{invite_id}/resend` · `POST /bookings/{invite_id}/stop` |
| Call-drop recovery | `GET /recovery/leads/{id}` · `POST /recovery/workflows/{id}/pause` · `/cancel` · `/send-followup` · `/reply` · `/callback` · `POST /recovery/leads/{id}/do-not-email` · `GET /recovery/stats` |
| Email approvals | `GET /recovery/approvals` · `GET/PATCH /recovery/approvals/{message_id}` · `POST /recovery/approvals/{message_id}/approve` · `POST /recovery/approvals/{message_id}/reject` |
| Help | `POST /help/ask` (Ask KHOJ) |
| Workspace | `GET/PUT /workspace/telephony` · `PUT /workspace/handoff/availability` · `GET/PUT/DELETE /workspace/scoring` · `GET/POST /workspace/members` · `DELETE /workspace/members/{id}` · `GET/POST /workspace/dnc` · `DELETE /workspace/dnc/{id}` · `PATCH /workspace/me` |
| Notifications | `GET /notifications` · `POST /notifications/{id}/read` · `POST /notifications/read-all` |
| Analytics | `GET /analytics/overview` · `GET /analytics/journey` |
| Billing | `GET /billing/plans` · `GET /billing/subscription` · `GET /billing/estimate` · `POST /billing/change-plan` · `POST /billing/confirm` |
| Integrations | `GET /integrations` · `PUT /integrations/webhook` · `POST /integrations/webhook/test` · `PUT/DELETE /integrations/hubspot` · `POST /integrations/hubspot/import` · `POST /integrations/hubspot/push/{lead_id}` · `PUT /integrations/crm/zoho` · `PUT /integrations/crm/pipedrive` · `DELETE /integrations/crm/{provider}` · `POST /integrations/crm/{provider}/import` · `POST /integrations/crm/{provider}/push/{lead_id}` · `GET /integrations/deliveries` · `POST /integrations/deliveries/{id}/retry` · `POST /integrations/api-key` |
| Public API | `POST /public/leads` · `GET /public/leads` · `GET /public/booking/{token}` · `POST /public/booking/{token}/opened` · `POST /public/booking/{token}/scheduled` |
| Admin | `GET /admin/overview` · `GET /admin/tenants` · `PATCH /admin/tenants/{id}` · `GET /admin/users` · `PATCH /admin/users/{id}` · `GET /admin/approvals` · `POST /admin/approvals/{tenant_id}` · `GET /admin/campaigns` · `POST /admin/campaigns/{id}/pause` · `GET /admin/lead-quality` · `GET /admin/voice-agents` · `GET /admin/recovery` · `GET /admin/settings` · `GET /admin/audit` · `GET /admin/fraud` · `POST /admin/fraud/{id}/resolve` |
| Scheduled jobs | `GET /cron` · `GET/POST /cron/{job}` (need `CRON_SECRET`; switched off when it is empty) |
| Twilio webhooks | `GET /twilio/audio/{id}` · `POST /twilio/voice/answer` · `/turn` · `/status` · `/recording` · `/transfer/whisper` · `/transfer/accept` · `/transfer/result` · `/inbound` · `/relay/ended` · WebSocket `/twilio/voice/relay/{call_id}` |
| Other webhooks | `POST /webhooks/email/inbound` (Resend replies and bounces, Svix-signed) · `POST /webhooks/sms/received` (SMS replies from the gateway phone, signed) |

---

## 26. Data model

| Table | Holds |
|---|---|
| `tenants` | Workspace, account type (`business` / `individual`), plan, trial end, products, quotas, telephony mode and encrypted credentials, transfer availability, integration settings |
| `users` | Email, bcrypt hash, role, language, last login, signup IP |
| `auth_sessions` | One sign-in on one device; the refresh token is stored only as a hash, so revoking the row ends access |
| `business_profiles` | Company or person details, services, value propositions, ideal customer, FAQs, search phrases, buyer channels, source documents, validation verdict |
| `talent_profiles` | An individual's marketplace profile and the `published` switch |
| `matches` | A company's interest in one person for one role, with status |
| `agent_sessions` | A company's conversation with a person's AI agent: transcript, summary, open points, next step |
| `meetings` | Proposed and confirmed meetings with a join link |
| `discovery_runs` | Criteria, sources, progress, counts, errors |
| `leads` | Contact and company fields, origin, source provenance, per-field `field_sources`, four-factor scores, evidence, status, interest score, time zone |
| `lead_segments` | Saved lead filters |
| `discovered_contacts` | Every email or phone found for a lead after it was generated, with its evidence, whether or not it was written to the lead |
| `enrichment_jobs` / `enrichment_cache` | Contact-discovery runs and their outcome; public lookups (a site's scrape, a search, a Hunter answer) reused across leads |
| `campaigns` | Settings listed in [Campaigns](#18-campaigns) |
| `campaign_leads` | Enrolment: status, attempts, next attempt, callback time, outcome, skip reason |
| `calls` | Direction, channel, status, transcript (with each agent line's decided outcome), language changes, recording, duration, agent outcome, AI analysis |
| `contact_plans` | The follow-up state for one lead after calls that did not reach them: latest outcome, callbacks asked for by text |
| `booking_invites` | A booking link texted to a prospect who asked for a person, one per call |
| `sms_messages` | Each text message and the queue row that sends it; the gateway refuses a retried duplicate |
| `recovery_workflows` | One attempt to win back a prospect who hung up on the AI call |
| `email_messages` | Each email in or out, and for outbound the queue row that sends it exactly once |
| `email_reply_analyses` | What the AI made of one inbound reply, as structured fields, kept apart from the reply itself |
| `email_suppressions` | Addresses a workspace must not email again — the email counterpart of `do_not_call` |
| `do_not_call` | Per-workspace blocked numbers |
| `crm_connections` | Encrypted connections to Zoho CRM and Pipedrive (HubSpot lives on the tenant) |
| `deliveries` | Each outbound webhook or CRM delivery, kept and retried until it lands |
| `background_jobs` | Deferred work (a discovery run, a call's analysis) kept until it is done, so a restart loses nothing |
| `job_locks` / `rate_counters` | Leases so only one instance runs each scheduled job; rate-limit counters shared by every instance |
| `notifications` | In-app notifications per workspace |
| `audit_logs` | Who did what, when, from where |
| `usage_records` | Metered usage for quotas and billing |
| `fraud_flags` | Rule, severity, detail, resolution |

All timestamps are timezone-aware UTC on both SQLite and PostgreSQL. The schema is owned by Alembic migrations in `backend/migrations`; the application applies pending migrations at startup. See [Operations](docs/OPERATIONS.md#schema-migrations).

---

## 27. Frontend

| Route | Screen |
|---|---|
| `/login`, `/register` | Sign in; create a company or individual account |
| `/privacy` | Privacy notice (public) |
| `/b/:token` | Public booking page a prospect opens from a texted link (embeds the Calendly event) |
| `/onboarding` | Describe the business or upload a CV, review what the AI understood, choose products; individuals choose whether companies can find them |
| `/dashboard` | Company Overview with the journey tracker and shortcuts, or the individual's overview |
| `/discover` | Lead Discovery / Find Opportunities: criteria, sources, runs, schedule |
| `/leads`, `/leads/:id`, `/leads/import` | Lead or opportunity list with plain-language search and saved segments; detail with score breakdown, contacts, follow-up and recovery; CSV/XLSX import |
| `/talent` | Find People (companies) |
| `/matches`, `/matches/:id` | Conversations (companies) or Companies (individuals): agent chat, summary, meeting proposal |
| `/meetings` | Upcoming and past meetings for both sides |
| `/my-profile` | The individual's marketplace profile and visibility |
| `/campaigns`, `/campaigns/new`, `/campaigns/:id` | Campaign list, builder, live progress |
| `/calls`, `/calls/:id` | Voice Agents: call log; one call's transcript, key moments, recording, language changes and AI analysis |
| `/call-outcomes` | Call Outcomes: what happened on every AI call — meetings requested, callbacks, missed calls and when the AI tries again, prospects who were not a fit |
| `/test-call` | Live Call Demo with the AI agent in the browser |
| `/prospects` | Qualification Review: interested prospects ready for the team |
| `/approvals` | Email Approvals: AI-written emails waiting for a person |
| `/analytics` | KPIs, funnel, daily activity, source performance, fit distribution, call outcomes, sentiment |
| `/plans` | Workspace & Billing: plans and usage |
| `/settings` | Tabs: Business profile · Calling · CRM & integrations · Team · Do-Not-Call · Account (including Delete account) |
| `/admin` | Admin console (platform admins only) |

Every screen is lazy-loaded and works at phone width (checked at 390 px). The interface is available in English,
Hindi, Gujarati and Spanish; anything not yet translated falls back to English.

Scripts: `npm run dev` · `npm run build` (typecheck + production build) · `npm run preview` · `npm run lint` (oxlint).

---

## 28. Mobile apps (Android / iOS)

The phone apps are the same React app, so they always match the web UI. There are two ways onto a phone.

### On a phone today, from this PC (iPhone or Android, no app store, no Mac)

The backend serves the built web app and its API from one address, so one public HTTPS tunnel is enough:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/phone.ps1                                   # a new address each run (cloudflared)
powershell -ExecutionPolicy Bypass -File scripts/phone.ps1 -Domain your-name.ngrok-free.app  # the same address every run (ngrok)
```

[scripts/phone.ps1](scripts/phone.ps1) opens the tunnel, builds the app for that address, starts the backend in its
own window and prints the link. Open the link on the phone and add it to the home screen — **iPhone:** Safari →
Share → **Add to Home Screen**; **Android:** Chrome → menu → **Add to Home screen** / **Install app**. It then opens
full screen with the KHOJ.AI icon, like an installed app. Close the backend and tunnel windows to stop.

- **A home-screen icon follows its address.** A cloudflared quick tunnel (no account) gets a new address every run,
  so the icon has to be added again. For one that lasts, use ngrok once: sign up, run
  `ngrok config add-authtoken <token>` with the token from https://dashboard.ngrok.com/get-started/your-authtoken,
  claim the free static domain at https://dashboard.ngrok.com/domains, and pass it as `-Domain` (or set `NGROK_DOMAIN`).
- **The backend starts with `DEBUG=false`** for the tunnel, because a public address must not accept unsigned
  Twilio or email webhooks, and with `PUBLIC_BASE_URL` and `FRONTEND_URL` set to the tunnel so phone calls and texted
  booking links reach it too. `backend/.env` is not changed.
- **Anyone with the link can open the sign-in page** while the tunnel runs. Stop it when the demo is over.

Install the tunnel tools with `winget install Cloudflare.cloudflared` and `winget install ngrok.ngrok`.

### Native apps (Capacitor)

- App name **KHOJ.AI**, app ID `com.aisalesagent.app`, Android scheme `https`.
- Android permissions: `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS`. iOS: microphone and speech-recognition usage descriptions (for browser test calls).

```bash
npm install                                     # Capacitor is a dependency; install it once

# Point the app at a backend the phone can reach, then copy the build into both projects
VITE_API_BASE_URL=http://<laptop-lan-ip>:8000/api/v1 npm run mobile:sync

npm run mobile:android   # Android Studio → Run, or Build → Build APK(s)
npm run mobile:ios       # macOS + Xcode only → Run
```

On Windows PowerShell set the address first: `$env:VITE_API_BASE_URL = 'https://<host>/api/v1'; npm run mobile:sync`.
Or let the tunnel script do it: `scripts/phone.ps1 -Domain your-name.ngrok-free.app -Native` builds the app pointed
at the tunnel and copies it into both projects. A native build needs an address that does not change — an ngrok
static domain or a deployment — or it stops working when the tunnel closes. Building the APK needs Android Studio,
and the iOS app needs a Mac with Xcode; the home-screen route above needs neither. Both routes show the
KHOJ.AI icon.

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

## 29. Deployment

Production runs on three services, set up step by step in **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**:

| Part | Where | Notes |
|---|---|---|
| Web app | Vercel | `vercel.json` builds the Vite app with `VITE_API_BASE_URL` pointing at the API and sends every path to `index.html` |
| API | Railway | The Docker image in `backend/`, health-checked at `/api/v1/health` |
| Database | Supabase PostgreSQL | Migrations run at startup over a direct (non-pooled) connection, `DIRECT_DATABASE_URL` |

After the first deploy:
1. On the API, set `PUBLIC_BASE_URL` (its own URL), `FRONTEND_URL`, `CORS_ORIGINS` (the web URL plus `https://localhost` and `capacitor://localhost`), `PLATFORM_ADMIN_EMAILS`, `PLATFORM_CALL_ALLOWLIST` and your keys.
2. Point the Twilio number's voice webhooks, the Resend webhook and the SMS gateway webhook at the deployed API.
3. Leave `AUTOMATIC_CALLS_PAUSED=true` until telephony is ready; **Call now** works either way.

Run a **single** API replica: the call audio cache, prepared call openings, each live call's cached context and most
rate limits live in process memory. Scheduled jobs take a leased lock either way. Backups, migrations and rollback
are in [docs/OPERATIONS.md](docs/OPERATIONS.md).

`render.yaml` is an alternative Render blueprint (API, PostgreSQL and static web on free plans) kept in the
repository. It is not the production setup.

---

## 30. Testing and verification

```bash
# Frontend
npx tsc -b --noEmit
npx vite build

# Backend: imports and route registration
cd backend && .venv/Scripts/python -c "import app.main"

# Backend: the whole suite (about 800 tests, about an hour), or one file
.venv/Scripts/python -m unittest discover -s tests
.venv/Scripts/python -m unittest discover -s tests -p test_key_chaining.py -v
```

Every test that touches the database builds its own scratch SQLite file. The shared fixture
(`tests/test_billing_campaign_safety.py`) must be imported before any `app` module: it points the app at the scratch
database, blanks `DIRECT_DATABASE_URL` and every real provider key a developer's `.env` may carry, and turns
in-process background work off, so no test can reach a live database, a real provider or a real phone.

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

## 31. Troubleshooting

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
| Deployed app is slow on first click | The API host was asleep (Render's free plan sleeps when idle). Wait up to a minute, or use an always-on plan |
| Mobile app can't reach the API | Build with a public `VITE_API_BASE_URL`, and include both Capacitor origins in `CORS_ORIGINS` |
| "Remove your team members first" when deleting | The workspace still has members. Remove them in Settings → Team |
| 401 / 402 / 429 errors | Session expired / trial ended / rate limit reached |
| Windows: every `git` command fails silently | Git's DLL folder is missing from PATH. Add `C:\Program Files\Git\mingw64\bin` to the user PATH and restart the IDE |
| Backend: `[WinError 10013] An attempt was made to access a socket…` | Port 8000 is already in use, usually by a backend still running in another window. Stop it, or start on another port and change the proxy `target` in `vite.config.ts` |
| A discovery run started locally never moves | The local server has `RUN_SCHEDULER=false`; also set `IN_PROCESS_WORK=true` |
| A campaign is running but nobody is called | `AUTOMATIC_CALLS_PAUSED` is `true` by default. Set it to `false` once telephony is ready; **Call now** works either way |
| Web or social discovery fails with HTTP 432 | That Tavily key has used its monthly searches. Add another key to `TAVILY_API_KEY` (comma-separated) or wait for the monthly reset |
| Emails to prospects are refused | Resend's test sender `onboarding@resend.dev` delivers only to the Resend account owner. Verify a domain and set `RESEND_FROM_EMAIL` to an address on it |
| "Your offering is being reviewed" banner | The offering is `needs_review`. A platform admin approves it under **Approvals** |
| AI replies are slow or fail with 429/503 | Add more keys (`GROQ_API_KEYS=k1,k2,k3`) and a second provider; a busy model or key rests while the next answers |

---

## 32. Known limits and roadmap

- **Live calling.** A real phone call was placed and completed on a Twilio trial (19 Sep 2026). Live transfer, booking links by text, missed-call follow-up and mid-call language switching are covered by automated tests but not yet confirmed on a live call. A trial account calls only verified numbers and plays a trial notice before each call.
- **Speech recognition on the phone** uses Twilio `<Gather>`, which drops digits and units in Indian-accented English. Interruptions work on [Conversation Relay](#how-a-phone-call-works) (English and Hindi, off by default, not yet tried on a real call). Sarvam recognition on the phone path is the next step.
- **Emails.** Recovery and missed-call emails are sent through Resend once a sending domain is verified. The follow-up email written after an ordinary call is a draft for the team.
- **Contact enrichment.** Contact discovery reads the company's own site (plain HTML, no JavaScript rendering) and optionally asks Hunter for an email; direct personal contacts are found only where a site or Hunter ties them to the person. Next: extract buyer emails from tenders.
- **LinkedIn** has no public post-search API, and scraping violates its terms. LinkedIn and X posts are found through Tavily web search and X's official API only, and buyer-intent posts there are rare.
- **Scaling.** Scheduled jobs take a leased lock, so a second API instance is safe, but in-memory caches and most rate limits are per instance. Moving the schedulers into their own worker is the next step — see [Operations](docs/OPERATIONS.md#running-more-than-one-instance).
- **Translations.** The interface is in English, Hindi, Gujarati and Spanish; text not yet translated falls back to English.
- **Mobile.** Android and iOS projects are ready but not yet built on a device; iOS builds need a Mac with Xcode.

---

## Field notes

What was learned by running KHOJ.AI against live sources, a live AI and a real phone.

### Discovery source quality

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

### The first live call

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

#### Calling from a Twilio trial account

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

### Call agent behaviour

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

---

See [AGENTS.md](AGENTS.md) for coding conventions and [docs/SETUP.md](docs/SETUP.md) for the full setup walkthrough.
