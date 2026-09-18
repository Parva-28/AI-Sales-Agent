# Running KHOJ.AI in production

Schema changes, multi-instance safety, health checks, backups and rollback.
Commands assume you are in `backend` and use the project virtual environment
(`.venv/Scripts/python` on Windows, `.venv/bin/python` elsewhere).

## Schema migrations

The database schema is owned by Alembic, in `backend/migrations/versions`. The
application applies pending migrations itself at startup, so a deploy never
needs a separate release step.

`create_all` is no longer used. It only ever created missing tables: a column
added to a table that already existed was silently skipped, which is invisible
in development (where the database is usually empty) and destructive in
production (where it is not).

**After changing a model:**

```
.venv/Scripts/python -m alembic revision --autogenerate -m "what changed"
```

Read the generated file before committing it. Autogenerate is a first draft: it
does not see data migrations, and it renders a rename as a drop plus an add,
which loses the column's data. Then apply it:

```
.venv/Scripts/python -m alembic upgrade head      # apply
.venv/Scripts/python -m alembic downgrade -1      # undo the last one
.venv/Scripts/python -m alembic current           # where this database stands
.venv/Scripts/python -m alembic upgrade head --sql   # print the SQL, change nothing
```

Migrations are written against SQLite and PostgreSQL together. SQLite cannot
`ALTER` most columns, so `migrations/env.py` turns on batch mode, which rebuilds
the table instead. Keep using `op.batch_alter_table` for column changes.

**Upgrading a database created before migrations existed.** On startup the
application looks for the `alembic_version` table. If it is missing but the
schema is there, the database is stamped — at `head` when it already holds every
current table, otherwise at `0001_baseline` — and pending migrations then run.
No data is touched. A database whose tables are partly newer than the baseline
is the one case this cannot judge: stamp it by hand with `alembic stamp <rev>`.

**Verify before deploying.** From `backend`:

```
.venv/Scripts/python -m unittest discover -s tests
```

`tests/test_platform_operations.py` covers the upgrade path, including a
database that predates migrations.

## Running more than one instance

The campaign engine, continuous discovery and enrichment run inside the API
process on a schedule. Two instances running the same tick would dial the same
prospect twice, so each tick first takes a leased lock from the `job_locks`
table (`app/core/locks.py`). Only the holder runs; the others skip that tick.

A lease expires on its own, so an instance that is killed mid-tick blocks
nothing. The trade-off is at the other end: a tick that runs longer than its
lease can be started again elsewhere while it is still working. The leases are
sized well above normal runtime (5 minutes for calling, an hour for discovery).

This makes a second instance *safe*, not *useful*: the work still happens on one
instance at a time. Moving the schedulers into their own worker process is the
next step, and the lock stays correct when that happens.

One thing is still per-instance and not shared:

- **Rate limiting** is in-process, so limits are per instance. Two instances
  means roughly twice the allowance until it moves to shared storage.

## Health checks

`GET /api/v1/health` is the host's health check (already wired in
`render.yaml`). It answers **200** when the database responds and **503** when
it does not, so a broken instance is taken out of rotation instead of serving
errors. The body reports the live schema revision, whether the scheduler is
running in that instance, and which integrations are configured:

```json
{
  "status": "healthy",
  "database": { "ok": true, "dialect": "postgresql", "schemaRevision": "0002_job_locks" },
  "scheduler_running": true,
  "ai_configured": true, "speech_configured": false,
  "telephony_configured": false, "payments_configured": false
}
```

`schemaRevision` is the quickest way to confirm a deploy actually migrated. A
database error is reported as its exception type only — the message can contain
the connection string, and this endpoint needs no authentication.

## Backups and restore

**Managed PostgreSQL (Render).** Paid plans keep daily backups with
point-in-time recovery; the free plan does **not**, and a free database is
deleted 30 days after it is created. Until the database is on a paid plan, take
your own copy on any day that matters:

```
pg_dump "$DATABASE_URL" --format=custom --file=khoj-$(date +%Y%m%d).dump
```

Restore into an empty database and let the application migrate it:

```
pg_restore --dbname="$TARGET_URL" --no-owner khoj-20260918.dump
```

Keep at least one copy off the host that holds the database. A backup that has
never been restored is not yet a backup — restore one into a scratch database
and sign in against it before you rely on it.

**Local SQLite.** `backend/ai_sales_agent.db` is a single file; copy it while
the server is stopped.

**What a restore does not bring back.** Call recordings live in Twilio, not in
the database. Encrypted credentials (Twilio, HubSpot, webhook secrets) are
decryptable only with the `ENCRYPTION_KEY`/`JWT_SECRET` they were written with:
restoring a database against different secrets leaves those workspaces needing
to re-enter their credentials. Store those secrets somewhere separate from the
database backup, and do not rotate them casually.

## Deploying and rolling back

1. Run the tests, the frontend typecheck and the production build.
2. Take a backup (above) if the release contains a migration.
3. Push. Render rebuilds, runs migrations at startup, and only routes traffic
   once `/api/v1/health` answers 200.
4. Check `schemaRevision` in the health body matches the revision you shipped.

**Rolling back.** Redeploying the previous image is enough *only* when the
release had no migration. If it did, roll the schema back first
(`alembic downgrade -1` against the production URL) and then redeploy, or the
older code will meet a newer schema. Migrations that drop a column are not
reversible in practice — the data is gone — so prefer adding a new column and
removing the old one in a later release.

**Before the first public deploy:** set `JWT_SECRET` (the app refuses to start
in production without it), set `PLATFORM_CALL_ALLOWLIST` so the platform's
Twilio number can only ring phones that agreed to be called, and set
`CORS_ORIGINS` to the web host.

## Event delivery to customers' systems

Everything sent to a workspace's webhook or HubSpot is written to the
`deliveries` table first, then sent by a worker every 15 seconds. Nothing is
lost to a restart, and a receiver that is down gets the event when it returns.

- Attempts: 7 in total, waiting 1 min, 5 min, 15 min, 1 h, 6 h then 24 h. After
  that the delivery is marked `failed` and waits for someone to retry it.
- Each attempt uses the workspace's *current* URL, secret and CRM token, so
  correcting a wrong URL or reconnecting HubSpot rescues everything pending.
- A workspace sees the outcome under **Settings → CRM & integrations →
  Delivery history**, and an owner can retry a failed delivery there or through
  `POST /integrations/deliveries/{id}/retry`.
- Signing is unchanged: the receiver still verifies `X-ASA-Signature` as
  HMAC-SHA256 of the raw body.

To check the backlog directly:

```sql
SELECT status, count(*) FROM deliveries GROUP BY status;
SELECT event, attempts, last_error FROM deliveries WHERE status = 'failed';
```

## Sessions

Signing in creates a row in `auth_sessions`. The access token is a short-lived
JWT (`ACCESS_TOKEN_MINUTES`, 60 by default) naming that session; the browser
renews it with a refresh token, which is replaced on every renewal and stored
only as a hash.

This is what makes signing out real: the session row is revoked, so every token
from it stops working on the next request instead of remaining valid until it
expires. A password change ends every other session. People can see and end
their own devices under **Settings → Account → Signed-in devices**.

If an account is compromised, end its sessions from the database:

```sql
UPDATE auth_sessions SET revoked_at = now(), revoked_reason = 'incident'
WHERE user_id = '<user id>' AND revoked_at IS NULL;
```

Sessions that ended over 30 days ago are deleted daily by the scheduler.

**What this does not do.** Tokens live in the browser's `localStorage`, so a
cross-site scripting bug on the app's own origin could still read them. Short
access tokens, refresh rotation with reuse detection, and instant revocation
limit the damage rather than removing the risk; moving refresh tokens to
`HttpOnly` cookies is the next improvement, and needs the mobile apps to be
handled at the same time.
