# Deploying KHOJ.AI (Vercel + Railway + Supabase)

Production is split across three hosts. Vercel serves the built React app and
nothing else. Railway runs the FastAPI API as one always-on process, which also
runs the background scheduler and receives every Twilio and Resend webhook.
Supabase holds the PostgreSQL database.

## What runs where

| Piece | Where | Configured by |
|---|---|---|
| Frontend (web) | Vercel, static Vite build | `vercel.json`, `.vercelignore` |
| API | Railway, `https://khoj-api-production.up.railway.app` | `backend/Dockerfile`, Railway service variables |
| Background jobs | Inside the Railway API process (APScheduler) | `RUN_SCHEDULER=true` |
| Database | Supabase PostgreSQL | pooled URL for the app, direct URL for migrations |
| Webhooks (Twilio, Resend) | The Railway API domain | `PUBLIC_BASE_URL` |
| Android / iOS apps | Capacitor shells around the same `dist/` | `capacitor.config.ts` |

### Why the API is not on Vercel

The API was first deployed as a Vercel function and moved to Railway in commit
`a8dacb1`. Three things need a process that outlives a single request:

- **The scheduler.** The campaign engine places calls every 30 seconds.
  Vercel Cron runs at most once a day on the Hobby plan, which cannot run a
  calling platform.
- **Call audio.** Speech synthesised by Sarvam is kept in process memory for
  ten minutes, and Twilio downloads it from `/api/v1/twilio/audio/{id}`. The
  request must reach the process that made it.
- **The call opening.** The agent's first line is written and voiced while the
  phone rings and held in memory until the answer webhook arrives. Without it,
  Twilio can hang up before the agent speaks.

All three work because Railway keeps one process running.

## 1. Database (Supabase)

Take **two** connection strings from the Supabase project:

- `DATABASE_URL` is the **transaction pooler**
  (`…pooler.supabase.com:6543`). `app/db.py` spots port `6543` and turns off
  asyncpg's prepared-statement cache, which a transaction-mode pooler cannot
  keep between requests. Set `DB_POOLED_CONNECTION=true` as well, so this still
  holds if the port ever changes.
- `DIRECT_DATABASE_URL` is the **direct** connection
  (`db.<project>.supabase.co:5432`). Alembic needs session state that the
  pooler does not keep. Both startup migrations and `scripts/migrate.py` use
  this URL when it is set.

`app/db.py` rewrites `postgres://` and `postgresql://` to the asyncpg driver, so
paste whichever form Supabase gives you.

## 2. API on Railway

Configure the Railway service like this:

- **Root directory** `backend`. `backend/Dockerfile` builds the image:
  Python 3.13-slim, `pip install -r requirements.txt`, then `app/`,
  `alembic.ini` and `migrations/`. It starts
  `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'`,
  and Railway supplies `PORT`.
- **One replica, one worker.** The scheduler's jobs take database leases, so a
  second copy would not double-dial anyone. The call audio, the prepared call
  openings and most rate-limit counters live in process memory, though, and a
  second replica would miss them. Before scaling out, move those into the
  database or a shared cache, and move the scheduler into its own process.
- **Health check path** `/api/v1/health`. It returns 503 when the database
  cannot be reached, so a broken deploy is taken out of rotation.
- **Public domain** `khoj-api-production.up.railway.app`. This exact origin
  goes into `PUBLIC_BASE_URL`, into the frontend build (section 5) and into
  both webhook configurations (section 7).

## 3. Migrations

Railway runs one long-lived process, so either option is safe:

- **On startup:** set `RUN_MIGRATIONS_ON_STARTUP=true`. On boot the API
  upgrades the database to `head` over `DIRECT_DATABASE_URL`. This is the
  simplest option.
- **As a deploy step:** set `RUN_MIGRATIONS_ON_STARTUP=false` and run the
  script before the new version serves traffic. A failed migration then shows
  up as a failed deploy, not as a 500 on a user's request.

```bash
cd backend
DIRECT_DATABASE_URL='postgresql://...' .venv/Scripts/python scripts/migrate.py
```

`--check` reports the state and exits non-zero while anything is pending. Put
that in CI. The script refuses to run when the migration graph has more than
one head, because `upgrade head` cannot resolve a fork.

The script also refuses a non-local database unless you pass `--yes`.
`DIRECT_DATABASE_URL` takes precedence over `DATABASE_URL`, so without that
guard a local run could reach production without saying so. Use `--url` to
point it somewhere else explicitly.

The current head revision is `0018_call_language_state` (live language switching; it follows `0017_crm_connections`).

Migrate the shared database only together with the build that carries the new
revision. An API that starts against a database recorded at a revision it does
not contain refuses to start (`app/db.py`), so migrating ahead of the deploy
turns the next restart of the running service into a crash loop. That happened
on 25 Sep 2026: the database reached 0017 while Railway still ran a 0016 build,
and it answered 502 until the build with 0017 was deployed.

## 4. Environment variables (Railway service)

Set these as Railway service variables. None of them belong in the
repository. `backend/.env` is gitignored, and `.vercelignore` keeps every env
file out of the Vercel upload.

**Required**

| Variable | Value |
|---|---|
| `DATABASE_URL` | Supabase transaction-pooler URL (port 6543) |
| `DIRECT_DATABASE_URL` | Supabase direct URL (migrations) |
| `DB_POOLED_CONNECTION` | `true` |
| `JWT_SECRET` | 48+ random bytes: `python -c "import secrets; print(secrets.token_urlsafe(48))"`. With `DEBUG=false` the API refuses to start on the default |
| `ENCRYPTION_KEY` | Fernet key for stored tenant credentials. **Carry the existing one over**, or every stored Twilio, HubSpot, Zoho CRM and Pipedrive credential becomes unreadable |
| `PUBLIC_BASE_URL` | `https://khoj-api-production.up.railway.app`. Must match exactly what Twilio calls, or signature checks fail |
| `FRONTEND_URL` | `https://<vercel domain>`. Stripe's return URLs are built from it |
| `CORS_ORIGINS` | `https://<vercel domain>,capacitor://localhost,https://localhost`. The last two are the iOS and Android apps |
| `PLATFORM_ADMIN_EMAILS` | Comma-separated admin accounts |
| `PLATFORM_CALL_ALLOWLIST` | E.164 numbers the platform's Twilio number may ring. Keep it set: anyone can register |
| `DEBUG` | `false` |
| `RUN_SCHEDULER` | `true` |
| `RUN_MIGRATIONS_ON_STARTUP` | `true` or `false` (section 3) |

Leave `CRON_SECRET` **unset**. With the scheduler in-process, the
`/api/v1/cron/*` endpoints are not needed, and without a secret they answer 404.

**Feature keys**

- AI: `GROQ_API_KEY` (or `OPENROUTER_API_KEY`, `OPENAI_API_KEY`,
  `GEMINI_API_KEY`), with `AI_PROVIDER=auto`.
- Voice: `SARVAM_API_KEY`, plus `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` and
  `TWILIO_PHONE_NUMBER`.
- Email: `RESEND_API_KEY`, `RESEND_FROM_EMAIL`, `RESEND_FROM_NAME`,
  `RESEND_REPLY_TO` and `RESEND_WEBHOOK_SECRET`.
- Discovery: `TAVILY_API_KEY`, `X_BEARER_TOKEN`, `SAM_GOV_API_KEY`,
  `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET`. `TAVILY_API_KEY` also finds a
  lead's official website for contact discovery.
- Contact discovery (optional): `HUNTER_API_KEY` for the email fallback. The
  website scraper needs no key. Tuning: `HUNTER_DOMAIN_SEARCH_LIMIT`,
  `HUNTER_MIN_SCORE`, `CONTACT_SCRAPE_MAX_PAGES`, `CONTACT_SCRAPE_CACHE_HOURS`,
  `CONTACT_DISCOVERY_ON_SAVE`. See "Contact discovery" in
  [LEAD_WORKFLOWS.md](LEAD_WORKFLOWS.md#contact-discovery).
- Billing: `STRIPE_SECRET_KEY`, or `MANUAL_BILLING=true` for invoice billing.
  With neither, paid plan changes are blocked.
- Booking link by SMS: `SMSGATE_*`, `CALENDLY_*` and `BOOKING_*`. The order
  to set them in, and how to roll back, are in "Booking links by SMS" below.

> `DEBUG=false` is what makes webhook signature verification mandatory. With
> `DEBUG=true` an unsigned Twilio request is accepted. Never set it in
> production. One exception holds even with `DEBUG=false`: Twilio sends some
> of a call's requests unsigned (the answer fetch on a trial account), so a
> request for a call that is still live is accepted when its `CallSid` and
> `AccountSid` match that call. Anything else without a valid signature gets 403.

**Resend sender.** `RESEND_FROM_EMAIL` must be on a domain verified in Resend.
Resend answers 403 for an unverified domain. It also answers 403 when the
`onboarding@resend.dev` test sender writes to anyone but the Resend account
owner. The API now records Resend's own reason on the message, with addresses
blanked out, and shows it on the lead's recovery panel. Look there before
suspecting the key.

## 5. Frontend on Vercel

`vercel.json` holds the whole configuration:

```json
{
  "framework": "vite",
  "installCommand": "npm install",
  "buildCommand": "VITE_API_BASE_URL=https://khoj-api-production.up.railway.app/api/v1 npm run build",
  "outputDirectory": "dist",
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
}
```

- **The API address is baked into the build.** It is set inline in
  `buildCommand`, which overrides any `VITE_API_BASE_URL` set in the Vercel
  dashboard. To point the site at a different API, edit `vercel.json`.
- **Deep links survive a refresh.** Vercel serves real files first, so
  `/assets/*` comes from the build, and every other path falls through to
  `index.html` for the React router.
- **Nothing of the backend is uploaded.** `.vercelignore` excludes `backend/`,
  `api/`, every `.env` file, local `*.db` files, `android/`, `ios/`,
  `backend/tests/`, `samples/` and `docs/`. Vercel therefore cannot detect a
  Python function, and no secret or local data leaves the machine.
- **No Vercel Cron jobs.** They were removed in `a8dacb1` because the
  scheduler runs on Railway.
- **Deploys** run from the Git integration on every push to `main`. An empty
  commit (`git commit --allow-empty -m "Trigger Vercel deployment"`) forces a
  rebuild.

## 6. Mobile apps (Capacitor)

The Android and iOS apps wrap the same `dist/`. Build it against the Railway
API, then copy it into the native shells:

```bash
VITE_API_BASE_URL=https://khoj-api-production.up.railway.app/api/v1 npm run build
npx cap sync
```

Inside the WebView the app's origin is `https://localhost` on Android and
`capacitor://localhost` on iOS. Both must be in `CORS_ORIGINS`.

## 7. Webhooks

Point both providers at the Railway domain:

- **Twilio.** Set the phone number's voice webhook (inbound calls) to
  `https://khoj-api-production.up.railway.app/api/v1/twilio/voice/inbound`.
  Outbound calls set their own `answer`, `turn`, `status` and `recording` URLs
  from `PUBLIC_BASE_URL` when they are placed, so these need no Twilio console
  setting. Twilio signs over `PUBLIC_BASE_URL + path`, which is why that
  variable must be the exact Railway origin.
- **Resend.** Set the webhook to
  `https://khoj-api-production.up.railway.app/api/v1/webhooks/email/inbound`,
  with the events `email.received`, `email.delivered`, `email.bounced` and
  `email.complained`. The API checks the Svix signature against
  `RESEND_WEBHOOK_SECRET`.

- **SMSGate** (booking links). The gateway phone posts STOP replies to
  `https://khoj-api-production.up.railway.app/api/v1/webhooks/sms/received`.
  Register it with `scripts/register_sms_webhook.py`, as described in "Booking
  links by SMS" below.

Resend's `email.received` event carries metadata only: sender, subject and
ids. Before a reply is classified, the API reads its text and threading
headers from Resend's Receiving API (`GET /emails/receiving/{id}`) with
`RESEND_API_KEY`. That key therefore has to be allowed to read received mail,
not only to send. If replies reach the recovery panel empty, check the key's
access level first.

## 8. Background jobs

With `RUN_SCHEDULER=true` the API process runs these timers:

| Job | Every | What it does |
|---|---|---|
| campaign | 30 s | Places campaign calls, due retries and promised callbacks |
| delivery | 15 s | Pushes events to the customer webhook and every connected CRM (HubSpot, Zoho CRM, Pipedrive) |
| email-outbox | 10 s | Sends queued emails through Resend |
| jobs | 20 s | Runs call analysis and discovery chunks from `background_jobs` |
| enrichment | 30 s | Contact discovery: finds a lead's company website and reads its public contacts; Hunter fallback for email |
| recovery | 15 s | Sends recovery first emails and follow-ups |
| discovery | 30 min | Starts continuous discovery runs that are due |
| session-cleanup | 24 h | Removes finished sign-in sessions |
| sms-outbox | 10 s | Sends queued booking-link texts through SMSGate |
| booking | 30 s | Places the follow-up call for a booking link nobody used (off until `BOOKING_FOLLOWUP_ENABLED=true`) |

Every job takes a `JobLock` lease in the database before it runs. An
overlapping tick therefore does nothing and cannot email or dial anyone
twice.

**Hosts without a long-lived process.** The `/api/v1/cron/{job}` endpoints run
the same functions for such hosts. They need `CRON_SECRET`, sent as
`Authorization: Bearer <secret>`, an `X-Cron-Secret` header or `?secret=`.
Without a secret they return 404. Railway does not use them.

### How background work survives

Deferred work is written to `background_jobs` before it is attempted, and a
worker holding a lease claims it. If the process dies, the row stays pending,
the lease expires, and the next tick runs it again. Every handler is therefore
written to tolerate running twice. `(kind, key)` is unique, so a retried
provider webhook enqueues one job, not two.

Discovery runs in bounded chunks. Each chunk fetches from at most
`CHUNK_SOURCES` (2) sources or qualifies one batch of `CHUNK_QUALIFY_POSTS`
(8) posts, and writes its progress to the run row. On Railway the chunks run
back to back in a background task. `reclaim_stuck_runs` frees a run whose
worker died, rather than leaving it at `running` forever. A run that never
progresses is failed after `MAX_RUN_ATTEMPTS` (25).

## 9. Verification checklist

Run top to bottom after a deploy. Stop at the first failure.

- [ ] `GET https://khoj-api-production.up.railway.app/api/v1/health` returns
      `"status": "healthy"`, `database.ok: true`,
      `database.dialect: "postgresql"` and `database.schemaRevision:
      "0018_call_language_state"` once this build is deployed.
- [ ] In the same response `scheduler_running` is **`true`**. If it is false,
      no call, email or follow-up will ever be sent.
- [ ] `ai_configured`, `speech_configured` and `telephony_configured` are
      true. `payments_configured` is true only if Stripe is set.
- [ ] `python scripts/migrate.py --check` against the direct URL exits 0.
- [ ] `GET /api/v1/cron` returns 404, which confirms the cron endpoints are off.
- [ ] The frontend loads from Vercel, and a deep link such as `/approvals`
      survives a hard refresh.
- [ ] The browser's network tab shows API calls going to
      `khoj-api-production.up.railway.app`, with no CORS error in the console.
- [ ] Register a workspace, sign in and load the dashboard. This proves that
      database writes and JWT both work against Supabase.
- [ ] A POST to `/api/v1/twilio/voice/inbound` **without** a signature returns
      403. Use `inbound`: the per-call webhooks look up their `call_id` first,
      so they answer 422 or 404 before reaching the signature check.
- [ ] A POST to `/api/v1/webhooks/email/inbound` **without** a valid Svix
      signature returns 403.
- [ ] Place a test call to an allow-listed number. The call detail page fills
      in live, and afterwards a `call_analysis` row in `background_jobs`
      reaches `done`.
- [ ] Run a discovery. It reaches `completed` and creates leads.
- [ ] Recovery email: after a dropped call (answered, then hung up within 12 s
      without speaking), the first email reaches `sent` within about a
      minute: no delay by default (`RECOVERY_INITIAL_DELAY_MINUTES=0`), then
      the 15-second recovery tick and the 10-second outbox. A campaign that
      requires approval waits in
      `/approvals` instead. Reply to the email; the reply shows its text on the
      lead's recovery panel, which proves the Receiving API fetch works.
- [ ] The Railway logs contain no `No scheduler and no CRON_SECRET` warning.

## Known limitations

- **One replica only.** The call audio cache, the prepared call openings, each
  live call's cached context and the per-instance rate limits live in process
  memory (section 2). A second
  replica would serve some Twilio requests without them. The scheduler is
  lease-protected either way.
- **Only the correctness-critical rate limits are shared.** Sign-in (10/min),
  registration (5/min), business analysis (6/min), discovery runs (6/min) and
  dialling (20/min) are counted in the database, so they would hold across
  instances. Every other limit is a per-process approximation, which is all a
  general throttle needs.
- **`render.yaml` is not the production setup.** It is an alternative Render
  blueprint (API, Postgres and static web on free plans) kept in the
  repository. Production is the Vercel, Railway and Supabase setup described
  here.

## Booking links by SMS (Railway)

The API runs on Railway (Dockerfile; migrations at startup unless
`RUN_MIGRATIONS_ON_STARTUP=false`), the frontend on Vercel. Migration
`0016_booking_handoff` is additive: two new tables (`booking_invites`,
`sms_messages`), three nullable columns on `tenants`, one nullable indexed
column on `calls`. No existing row is rewritten; every step checks before it
acts, so re-running it is harmless.

**Order**

1. Back up the database (`pg_dump`, see OPERATIONS.md).
2. Railway variables, with automatic calls **off**:
   `SMSGATE_ENABLED=true`, `SMSGATE_BASE_URL`, `SMSGATE_USERNAME`,
   `SMSGATE_PASSWORD`, `SMSGATE_DEVICE_ID` (the tested phone),
   `CALENDLY_TOKEN`, `CALENDLY_EVENT_TYPE_URL`, `CALENDLY_API_BASE`,
   `BOOKING_FOLLOWUP_ENABLED=false`, `BOOKING_FOLLOWUP_MINUTES`,
   `BOOKING_MAX_FOLLOWUP_CALLS`, and `FRONTEND_URL` = the Vercel address.
3. Deploy the API first: the new API serves the old frontend unchanged, the
   old API cannot serve the new one. Confirm `/api/v1/health` shows
   `"schemaRevision": "0016_booking_handoff"`.
4. Deploy the frontend (`/b/:token` is served by the SPA rewrite).
5. Register the reply webhook from a checkout, with the production
   `SMSGATE_*` and `PUBLIC_BASE_URL` in the environment:
   `python scripts/register_sms_webhook.py` (`--list` to check). Copy the app's
   Settings → Webhooks → Signing Key into `SMSGATE_WEBHOOK_SIGNING_KEY` on
   Railway and restart.
6. Settings → Calling → *Booking link by text*: Ready; **Send test SMS**;
   **Save booking settings** (checks the Calendly token owns the event).
7. Prove STOP for real: get a booking link texted to your own phone, reply
   `STOP` from it, and confirm the lead shows *Stopped — they replied STOP*,
   the number is on the Do-Not-Call list, and Settings shows a last reply.
8. Only then set `BOOKING_FOLLOWUP_ENABLED=true` and restart. Invites texted
   while it was off are not scheduled retroactively.

**Rolling back**

- Stop automatic calls at once: `BOOKING_FOLLOWUP_ENABLED=false` and restart;
  due follow-ups are cancelled when they come up. `SMSGATE_ENABLED=false` stops
  new offers too — the agent falls back to transfer or "a colleague will call".
- Previous code: the older build refuses to start on a database recorded at a
  revision it does not know. From a checkout of this release, against the
  direct database URL, run
  `DATABASE_URL=<direct url> .venv/Scripts/alembic stamp 0015_call_meeting_at`,
  then redeploy the previous Railway deployment. This keeps the booking tables
  (the old code ignores them); redeploying this release later runs 0016 again
  harmlessly.
- Removing the data too: `alembic downgrade 0015_call_meeting_at` instead of
  `stamp` drops both tables and the four columns. Booking history is lost.
- Rolling the frontend back breaks links already texted: `/b/<token>` falls
  through to the app's sign-in.
