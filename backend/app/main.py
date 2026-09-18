"""
FastAPI application entry point for the AI Sales Agent backend.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import DEFAULT_JWT_SECRET, settings
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.db import database_status, init_db
from app.routers import (
    admin, analytics, auth, billing, business, calls, campaigns, discovery, enrichment, integrations, lead_segments, leads, notifications,
    talent, twilio_webhooks, voice, workspace,
)
from app.services import scheduler

logging.basicConfig(level=logging.DEBUG if settings.debug else logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.jwt_secret == DEFAULT_JWT_SECRET:
        if not settings.debug:
            raise RuntimeError("JWT_SECRET must be set in production (DEBUG=false).")
        logger.warning("Using the default JWT secret — set JWT_SECRET before deploying.")
    await init_db()
    if settings.run_scheduler:
        scheduler.start()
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
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, _exc: Exception):
    # Never leak internals (provider responses, stack traces) to clients.
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Something went wrong. Please try again."}, status_code=500)


API = "/api/v1"
for module in (auth, business, discovery, leads, campaigns, calls, voice, workspace, notifications, analytics,
               billing, admin, integrations, talent, twilio_webhooks):
    app.include_router(module.router, prefix=API)
app.include_router(enrichment.router, prefix=API)
app.include_router(lead_segments.router, prefix=API)
app.include_router(integrations.public_router, prefix=API)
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
    }


@app.get("/", tags=["System"])
async def root():
    return {"message": "AI Sales Agent API", "docs": "/docs", "health": f"{API}/health"}
