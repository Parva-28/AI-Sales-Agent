"""
FastAPI application entry point for the AI Sales Agent backend.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.config import DEFAULT_JWT_SECRET, settings
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.db import database_status, init_db
from app.routers import (
    admin, analytics, ask, auth, billing, booking, business, calls, campaigns, discovery, enrichment, integrations,
    lead_segments,
    leads, notifications,
    cron, recovery, sms_webhooks, talent, email_webhooks, twilio_webhooks, voice, voice_relay, workspace,
)
from app.services import scheduler

logging.basicConfig(level=logging.DEBUG if settings.debug else logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

API = "/api/v1"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.jwt_secret == DEFAULT_JWT_SECRET:
        if not settings.debug:
            raise RuntimeError("JWT_SECRET must be set in production (DEBUG=false).")
        logger.warning("Using the default JWT secret — set JWT_SECRET before deploying.")
    # Migrating here suits a host that starts one process and keeps it. A
    # serverless host starts a process per cold start, so several would race the
    # same upgrade and every one would pay for it; there the migration is a
    # deploy step (backend/scripts/migrate.py) and this is switched off.
    if settings.run_migrations_on_startup:
        await init_db()
    else:
        logger.info("Skipping startup migration — run scripts/migrate.py as a deploy step")
    if settings.run_scheduler:
        scheduler.start()
    elif settings.cron_secret:
        logger.info("In-process scheduler disabled; jobs must be driven by %s/cron/*", API)
    else:
        logger.warning("No scheduler and no CRON_SECRET: no background job will run. "
                       "Calls, recovery email and follow-ups will not be sent.")
    yield
    scheduler.shutdown()


app = FastAPI(
    title="AI Sales Agent API",
    description="Multi-tenant AI sales platform: business understanding, lead discovery, qualification, AI calling.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    # ngrok-skip-browser-warning: sent by the app so a free ngrok tunnel returns the API, not its warning page.
    allow_headers=["Authorization", "Content-Type", "ngrok-skip-browser-warning"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, _exc: Exception):
    # Never leak internals (provider responses, stack traces) to clients.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    # This handler runs outside CORSMiddleware, so without these headers the browser
    # hides the 500 and the app can only report that the server is unreachable.
    headers = {}
    origin = request.headers.get("origin")
    allowed = settings.cors_origin_list
    if origin and ("*" in allowed or origin in allowed):
        headers = {"Access-Control-Allow-Origin": "*" if "*" in allowed else origin, "Vary": "Origin"}
    return JSONResponse({"detail": "Something went wrong. Please try again."}, status_code=500, headers=headers)


for module in (auth, business, discovery, leads, campaigns, calls, voice, workspace, notifications, analytics,
               billing, admin, integrations, talent, twilio_webhooks, voice_relay, email_webhooks, sms_webhooks,
               recovery, cron, ask):
    app.include_router(module.router, prefix=API)
app.include_router(enrichment.router, prefix=API)
app.include_router(lead_segments.router, prefix=API)
app.include_router(integrations.public_router, prefix=API)
app.include_router(booking.router, prefix=API)
app.include_router(booking.public_router, prefix=API)
app.include_router(talent.matches_router, prefix=API)
app.include_router(talent.meetings_router, prefix=API)


@app.get(f"{API}/health", tags=["System"])
async def health_check(response: Response):
    """Liveness for the host's health check, and the operational facts on call.

    Returns 503 when the database is unreachable, so a deploy that cannot serve
    requests is taken out of rotation instead of answering with errors.
    """
    from app.services.gemini_service import gemini_service
    from app.services.voice_service import voice_service

    database = await database_status()
    if not database["ok"]:
        response.status_code = 503
    return {
        "status": "healthy" if database["ok"] else "degraded",
        "version": "2.0.0",
        "database": database,
        "scheduler_running": scheduler.scheduler.running,
        "ai_configured": gemini_service.is_configured(),
        "speech_configured": voice_service.stt_available(),
        "telephony_configured": settings.twilio_configured,
        "payments_configured": bool(settings.stripe_secret_key),
        # Yes/no only: enough to confirm a deploy's settings without showing them.
        "followup": {
            "automatic_calls_paused": settings.automatic_calls_paused,
            "reply_to_configured": bool(settings.followup_reply_to or settings.resend_reply_to),
            "email_configured": settings.email_configured,
            "sms_configured": settings.sms_configured and bool(settings.smsgate_webhook_signing_key),
        },
    }


# The web app, served from the same address as the API once it has been built
# (`npm run build` writes dist/). An iPhone opens that address in Safari and adds
# it to the home screen, which is how the app runs on iOS without a Mac to build
# the native shell; one origin also means one tunnel and no CORS.
WEB_DIST = Path(__file__).resolve().parents[2] / "dist"


def _web_index() -> Path | None:
    index = WEB_DIST / "index.html"
    return index if index.is_file() else None


@app.get("/", tags=["System"], response_model=None)
async def root():
    index = _web_index()
    if index:
        return FileResponse(index, headers={"Cache-Control": "no-cache"})
    return {"message": "AI Sales Agent API", "docs": "/docs", "health": f"{API}/health"}


@app.get("/{path:path}", include_in_schema=False)
async def web_app(path: str):
    """Files of the built web app, and index.html for its client-side routes."""
    index = _web_index()
    if not index or path.startswith(("api/", "docs", "redoc", "openapi")):
        raise HTTPException(404, "Not found")
    root = WEB_DIST.resolve()
    file = (root / path).resolve()
    if file.is_file() and root in file.parents:
        return FileResponse(file)
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
