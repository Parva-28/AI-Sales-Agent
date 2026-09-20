# KHOJ.AI — submission runbook

Everything needed to go from "works on a laptop" to "submitted", in order. Tick the boxes as you go.

---

## 0. Read the form first (Parva, 20 min)

Nothing below is settled until this is filled in. Copy the answers here:

| Question | Answer |
|---|---|
| Submission deadline — exact hour and time zone | |
| Is the team registered? | |
| Can the entry be edited after submitting? | |
| Maximum video length | |
| Video hosting (YouTube unlisted / Drive / upload) | |
| Must the repo be public? Licence required? | |
| Is a mobile app (APK) required or scored? | |
| Slide deck required? | |
| Scoring categories and weights | |

**If the form allows edits, submit a draft entry immediately.** It turns a hard deadline into a soft one.

---

## 1. Lock the code (15 min)

- [ ] Parva tells Jenil: **no more pushes to `main` until we submit** — branches only.
- [ ] Commit and push everything (the assistant can do this).
- [ ] Confirm GitHub shows the new commit.

---

## 2. Deploy (about 90 min, the only step with unknowns)

- [ ] https://dashboard.render.com → **New → Blueprint** → pick the repo. `render.yaml` creates `khoj-api`, `khoj-db` and `khoj-web`, all on free plans.
- [ ] When the API is live, set these on **khoj-api** (Environment tab):

| Key | Value |
|---|---|
| `PUBLIC_BASE_URL` | `https://<api host>` |
| `FRONTEND_URL` | `https://<web host>` |
| `CORS_ORIGINS` | `https://<web host>,capacitor://localhost,https://localhost` |
| `PLATFORM_ADMIN_EMAILS` | the admin email you'll use |
| `OPENROUTER_API_KEY` (or `GROQ_API_KEY`) | your key |
| `PLATFORM_CALL_ALLOWLIST` | your own phone in +E.164, once Twilio is set up |

- [ ] On **khoj-web**, set `VITE_API_BASE_URL` to `https://<api host>/api/v1`, then redeploy it.
- [ ] Check `https://<api host>/api/v1/health` returns `"ai_configured": true`.

---

## 3. Make it judge-ready (30 min)

A fresh deployment has an empty database, and empty screens read as a broken product.

- [ ] Copy `samples/demo-accounts.example.json` to `backend/demo-accounts.json` and fill it with **real** details: a real company website, and real CVs (saved as `.txt`) from people who agreed — the team's own are fine.
- [ ] Run it against the live API:

```bash
cd backend
PYTHONPATH=. .venv/Scripts/python scripts/prepare_demo_accounts.py \
  --base-url https://<api host>/api/v1 --config demo-accounts.json
```

It registers the accounts through the normal API, lets the AI build each profile, publishes the individual so companies can find them, and runs one real discovery. It prints the logins at the end.

- [ ] Check the discovery line: if it created **0 leads**, widen the keywords in the company profile and run it again. Judges must land on real leads with working source links.
- [ ] Paste the logins into the README's "Try it" section and the submission form.
- [ ] Open a lead and click its source link. It must resolve.

---

## 4. Keep it awake and paid for (10 min)

- [ ] Free Render services sleep after ~15 idle minutes. Set up a free pinger (e.g. cron-job.org) hitting `https://<api host>/api/v1/health` every 10 minutes.
- [ ] Put a few dollars of credit on the AI provider so several judges at once can't exhaust a free tier.

---

## 5. What we may claim, and what we may not

Judges test claims. These were verified on **19 Sep 2026**:

**True today**
- The whole backend runs on real PostgreSQL: `backend/scripts/smoke_flow.py` walks every route group with real AI and passes (also on SQLite). `python -m unittest discover -s tests` passes 98 tests.
- Discovery returns real public posts with their original links. A live run on 19 Sep fetched 130 posts across 8 sources and produced a qualified lead with its Reddit source link.
- Every lead carries AI market intelligence: technology stack, hiring and funding signals, and likely competitors, shown on the lead page and exported with the rest.
- The interface itself switches language — English, हिन्दी, ગુજરાતી, Español — on desktop and on a phone.
- The AI agent holds a conversation **in Hindi and Gujarati** (checked with no Sarvam key), says it is an AI, says the call may be recorded, and refuses to quote prices it doesn't know.
- Browser AI calls produce a transcript, qualification (need, budget, decision-maker, timing), an interest score and a follow-up email draft.
- The marketplace works end to end: AI-ranked people search → conversation with a person's AI agent → meeting proposed and accepted.
- Anyone can delete their account and everything in it, including call recordings at Twilio.

**Not true yet — do not claim**
- ❌ Follow-up emails are **drafted, not sent**. The brief hands communication back to the
  client once a prospect responds, so this is deliberate, not missing.
- ❌ No iOS build (needs a Mac). The Android project is ready but not built.
- ⚠️ **One** live phone call has been placed (19 Sep 2026, 64 seconds, 7 turns, to a verified
  number on a Twilio trial — see the README). Say "we placed a live call", not "we place live
  calls": on a trial it only reaches verified numbers, and recording and voicemail detection
  are refused by Twilio.
- ⚠️ Natural Indian voices need a Sarvam key; the key is set and verified, but no phone call
  has yet been heard using it. Without it the browser's own voice speaks the text.
- ⚠️ LinkedIn/X discovery needs a Tavily key. The key is set; yield from those two sources is
  low, and tenders and job boards carry most of the real demand.
- ⚠️ "17 languages" is the conversation list in the code. The **interface** is translated into
  four (English, हिन्दी, ગુજરાતી, Español) and falls back to English elsewhere. Show two working
  and say the rest are configured.
- ⚠️ Market intelligence (tech stack, hiring and funding signals, competitors) is AI-inferred
  from the requirement and the company's public details. It is a signal, not verified fact.

---

## 6. Video (3 minutes, one take)

Warm the site up first by opening it. Say what's real as you go.

| Time | Screen | Say |
|---|---|---|
| 0:00–0:15 | Login page | "KHOJ.AI finds real work for companies and people, calls to qualify it, and books the meeting." |
| 0:15–0:45 | Onboarding → company profile | "We paste a real company website. The AI reads it and works out what they sell and who buys it." |
| 0:45–1:15 | Lead Discovery → leads list → open a lead → click the source link | "These are real public tenders, projects and job posts, scored, each with its original link. Nothing is seeded." |
| 1:15–1:50 | Live Call Demo, in Hindi | "The AI calls, says it is an AI, asks about need, budget and timing." Show the transcript building. |
| 1:50–2:10 | Call detail | "Afterwards: summary, qualification, interest score and a follow-up email drafted for the team." |
| 2:10–2:40 | Individual account: My Profile → Find Opportunities | "The other side: a person uploads a CV, the AI builds their profile and finds work for them." |
| 2:40–3:00 | Company: Find People → agent chat → meeting | "A company searches people, talks to that person's AI agent, and books a real meeting." |

Optional 15 seconds at the end: the terminal showing `smoke_flow.py` passing against PostgreSQL.

---

## 7. Paste-ready answers

**One line:** KHOJ.AI is an AI that finds real work for companies and people, calls to qualify it, and books the meeting.

**Problem:** Small companies and independent professionals both lose work to the same thing — nobody has time to search for opportunities every day, and nobody has time to chase them by phone. Requirements are posted publicly all the time, on tender portals, job boards and freelance sites, and go unanswered.

**What it does:** It reads a company's website or a person's CV, searches public sources for matching work, explains why each one fits and links to the original post, then an AI voice agent calls in English or Indian languages, qualifies the need, and writes the follow-up. Companies can also search people who are open to work and talk to each person's AI agent before booking a meeting.

**Tech:** React 19 + Vite + Tailwind (web, plus Capacitor Android/iOS shells), FastAPI + SQLAlchemy 2 on PostgreSQL, OpenRouter/Groq/Gemini for the AI, Sarvam for Indian-language speech, Twilio for telephony, HubSpot and signed webhooks for CRM, deployed on Render.

**What makes it different:** no seeded data — every lead comes from a public source with its link; both sides of the market get an AI agent; and it's safe to hand to strangers: a privacy notice, one-click account deletion, a call allow-list, a Do-Not-Call list and the agent always saying it's an AI.

**Known limits:** phone calling needs a Twilio number (the browser call demonstrates the same agent); follow-up emails are drafted, not sent; iOS needs a Mac to build.

---

## 8. Before you hit submit

- [ ] Someone other than Parva opens the live link on a **different device and network, in a private window** and reports what they see.
- [ ] README has the live URL, the logins and a privacy contact address.
- [ ] Tag the submitted commit: `git tag -a submission-2026-09 -m "Hackathon submission" && git push --tags`.
- [ ] Turn **off auto-deploy** on both Render services so later pushes can't change what judges see.
- [ ] Submit. Keep Saturday as buffer only.
