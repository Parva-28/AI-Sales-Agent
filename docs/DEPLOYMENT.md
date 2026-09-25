# Deploying KHOJ.AI to Vercel

Written for: whoever runs the production deploy.

The API is an ordinary FastAPI app. What changes on Vercel is not the code but
the *execution model*: there is no process between requests, so the background
jobs are triggered by cron instead of by a scheduler living in memory, and
migrations run as a deploy step instead of at startup. Everything else — the
database leases, the idempotency keys, the webhook signature checks, the tenant
scoping — is unchanged, because it was already written for multiple instances.

## What runs where

| Piece | Where | Notes |
|---|---|---|
| Frontend | Vercel static build | `npm run build` → `dist/`, SPA rewrite |
| API | Vercel service `api` | `backend/`, entrypoint `app.main:app` |
| Database | Neon / Supabase Postgres | pooled URL for the app, direct URL for Alembic |
| Background jobs | Vercel Cron → `/api/v1/cron/*` | same leased jobs the scheduler ran |
| Webhooks | Vercel production domain | no tunnel |

## 1. Database

Create a Postgres database and take **two** connection strings.

- `DATABASE_URL` — the **pooled** one (Neon's `-pooler` host, Supabase port
  6543). Set `DB_POOLED_CONNECTION=true` with it so asyncpg stops caching
  prepared statements, which a transaction-mode pooler cannot keep between
  requests.
- `DIRECT_DATABASE_URL` — the **direct** one. Alembic needs session state a
  pooler does not preserve.

`app/db.py` rewrites `postgres://` and `postgresql://` to the asyncpg driver, so
paste whichever form the provider gives you.

## 2. Migrations

Never on startup in production. Run them as a deploy step, before the new build
serves traffic:

```bash
cd backend
DIRECT_DATABASE_URL='postgresql://...' .venv/Scripts/python scripts/migrate.py
```

`--check` reports the state and exits non-zero when anything is pending, which
is what to put in CI. The script refuses to run if the migration graph has more
than one head — `upgrade head` cannot resolve a fork, and discovering that in
production is expensive.

## 3. Environment variables

Set these in the Vercel project (Production scope). None of them belong in the
repository; `.env` is gitignored and `.vercelignore` keeps it out of the upload.

**Required**

| Variable | Value |
|---|---|
| `DATABASE_URL` | pooled Postgres URL |
| `DIRECT_DATABASE_URL` | direct Postgres URL (migrations) |
| `DB_POOLED_CONNECTION` | `true` |
| `JWT_SECRET` | 48+ random bytes, `secrets.token_urlsafe(48)` |
| `ENCRYPTION_KEY` | Fernet key for stored tenant credentials — **carry the existing one over**, or every stored Twilio/HubSpot credential becomes unreadable |
| `CRON_SECRET` | `secrets.token_urlsafe(32)` |
| `PUBLIC_BASE_URL` | `https://<production-domain>` — must match exactly what Twilio calls, or signature checks fail |
| `FRONTEND_URL` | `https://<frontend-domain>` |
| `CORS_ORIGINS` | frontend origin, plus `capacitor://localhost,https://localhost` for mobile |
| `PLATFORM_ADMIN_EMAILS` | comma-separated admin accounts |
| `DEBUG` | `false` |
| `RUN_SCHEDULER` | `false` |
| `RUN_MIGRATIONS_ON_STARTUP` | `false` |

**Feature keys**: `GEMINI_API_KEY` / `GROQ_API_KEY`, `SARVAM_API_KEY`,
`TWILIO_ACCOUNT_SID` / `TWILIO_AUTH_TOKEN` / `TWILIO_PHONE_NUMBER`,
`RESEND_API_KEY` / `RESEND_FROM_EMAIL` / `RESEND_FROM_NAME` /
`RESEND_WEBHOOK_SECRET`.

**Frontend project**: `VITE_API_BASE_URL=https://<api-domain>/api/v1`.

> `DEBUG=false` is what makes webhook signature verification mandatory. With
> `DEBUG=true` an unsigned Twilio request is accepted. Never set it in
> production.

## 4. Background jobs

`vercel.json` declares the cron schedules. Vercel sends `CRON_SECRET` as
`Authorization: Bearer`, which is what the endpoints check, in constant time.
With no `CRON_SECRET` set the endpoints return 404 — so a host that runs the
in-process scheduler exposes nothing.

| Job | Was | Now | Effect |
|---|---|---|---|
| campaign | 30s | 1 min | calls placed up to ~60s later |
| delivery | 15s | 1 min | webhook/CRM push up to ~60s later |
| email-outbox | 20s | 1 min | recovery email sent up to ~60s later |
| enrichment | 30s | 2 min | — |
| jobs | n/a | 1 min | call analysis and discovery chunks |
| recovery | 5 min | 5 min | unchanged |
| discovery | 30 min | 30 min | see the limitation below |
| session-cleanup | 24h | daily 03:00 | unchanged |

Cron delivery is at-least-once and invocations can overlap. That is safe here
because every job takes a `JobLock` lease first: the second invocation finds the
lease held, does nothing, and returns 200 so the scheduler does not retry.

**Vercel Cron needs a Pro plan for sub-daily schedules.** On Hobby the minimum
is once per day, which is not enough to run a calling platform.

## 5. Webhooks

Point both providers at the production domain — no Cloudflare tunnel:

- Twilio voice: `https://<domain>/api/v1/twilio/voice/inbound`
- Resend: `https://<domain>/api/v1/webhooks/email/inbound`, event
  `email.received`

Twilio's signature is computed over `PUBLIC_BASE_URL + path`, so preview
deployments (different hostname) will fail verification. That is correct
behaviour, not a bug: only the production domain should receive real webhooks.

## 6. Verification checklist

Run top to bottom after the first deploy. Stop at the first failure.

- [ ] `GET /api/v1/health` returns `"ok": true`, `"dialect": "postgresql"` and
      the expected `schemaRevision`.
- [ ] `scheduler_running` is `false` in that response (the in-process scheduler
      must be off).
- [ ] `python scripts/migrate.py --check` against the direct URL exits 0.
- [ ] `GET /api/v1/cron` **without** the secret returns 401.
- [ ] `GET /api/v1/cron` **with** the secret lists all eight jobs, including `jobs`.
- [ ] After a test call, a `background_jobs` row for `call_analysis` reaches `done`.
- [ ] A discovery run advances across several cron ticks and reaches `completed`.
- [ ] Vercel → Project → Cron Jobs shows eight jobs and a recent successful run.
- [ ] Register a workspace, sign in, load the dashboard — proves DB writes and
      JWT both work against Postgres.
- [ ] A POST to the Twilio webhook **without** a signature returns 403.
- [ ] A POST to the Resend webhook **without** a valid Svix signature returns 403.
- [ ] Send a real test email and confirm an `email_messages` row reaches `sent`
      — proves the outbox cron actually fires.
- [ ] Frontend loads, a deep link such as `/approvals` survives a hard refresh
      (SPA rewrite), and the browser console shows no CORS error.
- [ ] Check the function logs for `No scheduler and no CRON_SECRET` — it means
      no background work will happen at all.

## Migrating safely

`scripts/migrate.py` refuses a non-local database unless you pass `--yes`. That
is deliberate: `DIRECT_DATABASE_URL` takes precedence over `DATABASE_URL`, so a
local run with an overridden `DATABASE_URL` would otherwise reach production
without saying so. Use `--url` to point it somewhere else explicitly.

## How background work survives

Deferred work is written to `background_jobs` before it is attempted and claimed
by a worker holding a lease. A killed invocation leaves the row pending, the
lease expires, and the next tick runs it again — so every handler is written to
tolerate running twice. `(kind, key)` is unique, so a retried provider webhook
enqueues one job, not two.

Discovery runs in bounded chunks: each invocation fetches from at most
`CHUNK_SOURCES` sources or qualifies at most `CHUNK_QUALIFY_POSTS` posts, writes
its progress to the run row, and asks to be called again. A run whose worker died
is freed by `reclaim_stuck_runs` rather than sitting at `running` forever, and one
that never progresses is failed after `MAX_RUN_ATTEMPTS`.

## Known limitations

**The opening line is not prepared on a serverless host.** `call_opening.prepare`
writes its result into process memory for the answer webhook to read, so it is
only useful when one process serves both. Where it cannot, it is skipped and the
agent generates the line live — the existing fallback. The first second of a call
is slightly slower; nothing is lost.

**Only the correctness-critical limits are shared.** The routes in
`ratelimit.SHARED_LIMITS` — sign-in, registration, business analysis, discovery
and dialling — are counted in the database, so every instance enforces the same
number. The rest of `RATE_LIMITS` stays in process memory and is a per-instance
approximation, which is all a general throttle needs to be.

**A shared counter costs a round trip.** Only the five routes above pay it, and
only after the in-memory check has already passed, so an obvious flood is still
rejected without touching the database.

**Discovery chunk sizes are untuned.** `CHUNK_SOURCES = 2` and
`CHUNK_QUALIFY_POSTS = 20` are conservative guesses, not measurements. Watch the
`overBudget` flag in the cron response and adjust.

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
