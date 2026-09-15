# AI Sales Agent — Setup Guide (from zero)

Follow top to bottom. Steps 1–4 get the product running with AI lead discovery.
Step 5 adds real phone calls. Steps 6–7 cover the mobile apps and deployment.

---

## 0. Prerequisites

| Need | Check | Get it |
|---|---|---|
| Node.js 18+ | `node --version` | https://nodejs.org/en/download |
| Python 3.11+ | `python --version` | https://www.python.org/downloads/ |
| Git | `git --version` | https://git-scm.com/downloads |
| Android Studio (only for the Android app) | — | https://developer.android.com/studio |
| Mac + Xcode (only for the iOS app) | — | https://apps.apple.com/app/xcode/id497799835 |

---

## 1. Run the backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # macOS/Linux: .venv/bin/pip
cp .env.example .env
```

Open `backend/.env` and set at minimum:

```env
DEBUG=true
JWT_SECRET=<any long random string, 32+ characters>
PLATFORM_ADMIN_EMAILS=you@yourcompany.com
OPENROUTER_API_KEY=sk-or-...
```

Start it:

```bash
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

- Health check: http://localhost:8000/api/v1/health
- API docs: http://localhost:8000/docs

## 2. Run the frontend

In a second terminal, from the project root:

```bash
npm install
npm run dev
```

Open http://localhost:5173

---

## 3. API keys — what each one unlocks

Add them to `backend/.env`, then restart the backend. Everything except the AI key is optional; the app says clearly what is unavailable without one.

| Key | Unlocks | Where to get it |
|---|---|---|
| `OPENROUTER_API_KEY` **(required)** | Business understanding, lead qualification, the call agent, call analysis | https://openrouter.ai/keys |
| `GROQ_API_KEY` (alternative) | The same, often faster | https://console.groq.com/keys |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | Real phone calls, voicemail, retries, inbound calls | https://www.twilio.com/try-twilio |
| `PUBLIC_BASE_URL` | Lets Twilio reach your machine (ngrok or a deployed URL) | https://dashboard.ngrok.com/signup |
| `SARVAM_API_KEY` | Natural Hindi and other Indian-language voices; microphone transcription in browser test calls | https://dashboard.sarvam.ai |
| `TAVILY_API_KEY` | LinkedIn and X public posts, company and directory web search in discovery | https://app.tavily.com |
| `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` | Reddit as a discovery source | https://www.reddit.com/prefs/apps (create app, type **script**) |
| `SAM_GOV_API_KEY` | US government tenders | https://sam.gov → Account Details → API key |
| `STRIPE_SECRET_KEY` | Paid plan checkout (test mode is fine) | https://dashboard.stripe.com/test/apikeys |
| HubSpot token (entered **in the app**, not in `.env`) | CRM contact import, and pushing interested prospects back | https://app.hubspot.com → Settings → Integrations → Private Apps |

Discovery already works with no extra keys, using EU TED tenders, UK Contracts Finder, Freelancer.com, Remotive, Jobicy and Hacker News.

---

## 4. First run in the app

1. **Register** at http://localhost:5173/register. Use the email you listed in `PLATFORM_ADMIN_EMAILS` to also get the admin console.
2. **Onboarding — describe the business.** Give a website, a description, or upload documents. A ready-made sample is in [`samples/Cloudwise-M365-Services-Brochure.docx`](../samples/Cloudwise-M365-Services-Brochure.docx).
3. **Review what the AI understood.** Fix anything wrong, especially the FAQs — the voice agent may only state facts from them.
4. **Choose products:** Lead Generation, AI Calling, or both.
5. **Discover leads:** Discover → Run discovery (about a minute). Every lead links to its original public post.
6. **Import your own list:** Leads → Import, using [`samples/sample-leads.csv`](../samples/sample-leads.csv) as a template.
7. **Test the agent without a phone:** open a lead → **Test call in browser**, speak (Chrome) or type, then **End** to see the transcript, qualification, interest score and follow-up email.
8. If the offering shows "needs review", sign in as the platform admin → **Platform Admin → Approvals** → approve. AI calling stays locked until it is approved.

---

## 5. Enable real phone calls

### 5a. Twilio
1. Sign up: https://www.twilio.com/try-twilio (verify email and phone).
2. Copy **Account SID** and **Auth Token** from https://console.twilio.com
3. **Buy a voice number:** https://console.twilio.com/us1/develop/phone-numbers/manage/search — tick **Voice**, then Buy. (Menu path: Phone Numbers → Manage → Buy a number.) Trial credit covers it.
4. **Verify the phone you will call** — trial accounts can only call verified numbers: https://console.twilio.com/us1/develop/phone-numbers/manage/verified (Phone Numbers → Manage → Verified Caller IDs).
5. **Enable the destination country** (e.g. India): https://console.twilio.com/us1/develop/voice/settings/geo-permissions (Voice → Settings → Geo permissions). Calls fail without this.

### 5b. ngrok (public HTTPS to your PC)
1. Sign up: https://dashboard.ngrok.com/signup
2. Copy your authtoken: https://dashboard.ngrok.com/get-started/your-authtoken
3. Optional free fixed address: https://dashboard.ngrok.com/domains
4. Run:
```bash
ngrok config add-authtoken <your-token>
ngrok http 8000
```
5. Copy the `https://….ngrok-free.app` address it prints.

### 5c. Connect it
Set these in `backend/.env`, then restart the backend:
```env
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=+1XXXXXXXXXX
PUBLIC_BASE_URL=https://<your-ngrok-subdomain>.ngrok-free.app
```
`/api/v1/health` should now report `"telephony_configured": true`.

### 5d. Inbound calls (optional)
On your number's page (Phone Numbers → Manage → Active numbers → click the number):
- **A call comes in** → Webhook → `https://<public-url>/api/v1/twilio/voice/inbound` (HTTP POST)
- **Call status changes** → `https://<public-url>/api/v1/twilio/voice/status` (HTTP POST)

### 5e. Place a call
Open a lead that has a phone number → **Call now with AI**. Or build a campaign: Campaigns → New campaign → choose leads, language, calling window, retries, voicemail and repeat → **Launch**. Watch progress under Calls.

---

## 6. Mobile apps (Android / iOS)

The apps are the same React app wrapped with Capacitor, so they always match the web UI.

```bash
# point the app at a reachable backend (ngrok URL or deployed URL)
VITE_API_BASE_URL=https://<your-api-host>/api/v1 npm run build
npx cap sync
npx cap open android      # Android Studio → Run
npx cap open ios          # macOS + Xcode only
```

`localhost` will not work from a phone — use the ngrok or deployed URL.

---

## 7. Deploy (for the demo)

1. Push the repo to GitHub.
2. https://dashboard.render.com → **New → Blueprint** → pick the repo. `render.yaml` creates the API, a Postgres database and the static web app.
3. On the API service set: `PUBLIC_BASE_URL` (its own URL), `FRONTEND_URL`, `CORS_ORIGINS` (web URL plus `https://localhost` and `capacitor://localhost`), `PLATFORM_ADMIN_EMAILS`, and your keys. `JWT_SECRET` is generated for you.
4. On the web service set `VITE_API_BASE_URL` to `<api-url>/api/v1`.
5. Repoint the Twilio webhooks at the deployed URL; ngrok is then unnecessary.

---

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Campaign will not launch | Missing Twilio keys, `PUBLIC_BASE_URL` is not public HTTPS, or the offering is not approved yet |
| Call fails instantly | Destination country not enabled in Geo permissions, or the number is not verified (trial accounts) |
| Calls worked, then stopped | The free ngrok address changes on restart — update `PUBLIC_BASE_URL` and restart |
| Discovery returns 0 leads | Keywords too narrow or minimum fit too high. Add `TAVILY_API_KEY` for LinkedIn/X and web sources |
| Discovered leads have no phone | Tenders, job posts and freelance projects rarely publish contacts — see the enrichment note in the README |
| Browser test call cannot hear you | Use Chrome and allow the microphone, or type replies. Server-side transcription needs `SARVAM_API_KEY` |
| 401 errors in the app | Session expired — sign in again |
| Backend will not start | `DEBUG=false` requires a real `JWT_SECRET` |
