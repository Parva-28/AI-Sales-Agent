# AGENTS.md — KHOJ.AI

Context for AI coding agents working in this repo. `README.md` covers the product, setup and deployment; this file covers conventions.

## Ground rules
- **No fake data or simulated flows.** Never add seeded leads, scripted calls or hard-coded metrics. If a capability needs a key that isn't configured, the API returns a clear 4xx/503 and the UI explains what's missing.
- **Source transparency.** Lead contact fields are stored only when they literally appear in the source post (`_explicit()` in `services/discovery.py`), on the company's public website (the Website Contact Scraper, `services/contact_scraper.py`), or come from the optional Hunter API (`services/hunter.py`), labelled as provider data. Record provenance in `Lead.field_sources` (`company_website:<page>`, `hunter_api:<domain>`) and each found contact's evidence in `DiscoveredContact`. Only empty fields are filled; a contact not tied to the company by page evidence stays a candidate for review.
- **Tenant isolation.** Every tenant-owned query filters by `tenant_id`. Load single rows with a helper that 404s on tenant mismatch (see `_get_lead`, `_get` in routers).

## Backend conventions (FastAPI, async SQLAlchemy 2)
- Settings: add every env var to `app/config.py` and `.env.example`.
- Models: `app/models/db_models.py`. Use `UTCDateTime()` for datetimes (SQLite drops tzinfo otherwise). Schema changes need an Alembic revision in `backend/migrations/versions/`; `app/db.py` applies them on startup. Guard each step with a fresh inspector (`inspector.info_cache.clear()`) — a database stamped at the baseline may already carry the column.
- JSON columns: **reassign, don't mutate** (e.g. `call.transcript = [*call.transcript, entry]`). SQLAlchemy doesn't track in-place mutation.
- Serialization: `app/core/serializers.py` (camelCase out). Side effects: `audit()`, `notify()`, `record_usage()` from `app/core/activity.py`. The caller commits.
- Gates: `ensure_active` / `ensure_lead_gen` / `ensure_calling` (`core/entitlements.py`). AI calling also requires `BusinessProfile.validation_status == "approved"` and `telephony_status(...).ready`.
- Outreach suppression: check **both** `DoNotCall` (phone) and `EmailSuppression` (email) before any contact leaves the system. `services/recovery.py` owns the email side.
- Fetching third-party pages: use `services/safe_fetch.py` (checks every redirect hop and the connected address, caps size, obeys robots.txt, reports CAPTCHAs and logins as blocked). Finding a contact must never start outreach: campaign auto-enroll skips phones whose provenance is enrichment.
- Email: `services/email/` is the provider abstraction (Resend adapter today). Never call a vendor directly — queue an `EmailMessage` and let `email_outbox` send it, so a retry cannot email a prospect twice.
- LLM calls: go through `gemini_service.generate_json/generate_object` (retry + backoff + JSON repair). Prompts live in `app/prompts/*.txt` and use `.format()`, so escape literal braces as `{{ }}`. Parse LLM output with `x.get(k) or default` and `ensure_str_list()`, because models return explicit `null`s.
- Background work: discovery runs via `asyncio.create_task`; the campaign engine and continuous discovery via APScheduler (`services/scheduler.py`, disabled with `RUN_SCHEDULER=false` in tests).
- Twilio webhooks (`routers/twilio_webhooks.py`) verify `X-Twilio-Signature`. Unsigned requests are accepted only when `DEBUG=true`.

## Frontend conventions (React 19, Vite, Tailwind 3, react-router 7)
- API: `src/lib/api.ts` (`api.get/post/put/patch/del/blob/download`, `errorText`). Types mirror the serializers in `src/lib/types.ts`.
- Auth/session: `src/lib/auth.tsx` (`useAuth`, route guards). UI strings for nav/common live in `src/lib/i18n.tsx`.
- Pages go in `src/screens/`, shared widgets in `src/components/shared/`, primitives in `src/components/ui/` (Button, Card, Badge, Modal, ScoreRing, Field, Common). Reuse the Tailwind tokens (`bg-canvas`, `text-text-primary`, `border-border-hairline`, `bg-accent`, …).
- Every page must work at phone width (Capacitor). Test with a 390px viewport.

## Verifying changes
- Frontend: `npx tsc -b --noEmit` and `npx vite build`.
- Backend: `python -c "import app.main"`, then exercise endpoints in-process with `httpx.ASGITransport` (set `DATABASE_URL` to a scratch SQLite file and `RUN_SCHEDULER=false`). A green typecheck doesn't prove an LLM-backed flow works; run it against a real key.
