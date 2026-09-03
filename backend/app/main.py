"""
FastAPI application entry point for the AI Sales Agent backend.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import discovery, scoring, recommendations, voice

# ── Create FastAPI Application ──
app = FastAPI(
    title="AI Sales Agent API",
    description="Backend API for AI-powered lead discovery, scoring, and voice qualification.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS Middleware ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Include Routers ──
app.include_router(discovery.router, prefix="/api/v1", tags=["Discovery"])
app.include_router(scoring.router, prefix="/api/v1", tags=["Scoring"])
app.include_router(recommendations.router, prefix="/api/v1", tags=["Recommendations"])
app.include_router(voice.router, prefix="/api/v1", tags=["Voice"])


# ── Health Check ──
@app.get("/api/v1/health", tags=["System"])
async def health_check():
    """Health check endpoint to verify the API is running."""
    from app.services.gemini_service import gemini_service
    from app.services.voice_service import voice_service
    provider = gemini_service._detect_provider()
    is_configured = provider != "none"
    voice_configured, voice_missing = voice_service.is_configured()
    return {
        "status": "healthy",
        "version": "1.0.0",
        "ai_provider": provider,
        "ai_model": settings.ai_model or "default",
        "ai_configured": is_configured,
        "voice_configured": voice_configured,
        "voice_missing": voice_missing,
    }


# ── Root Redirect ──
@app.get("/", tags=["System"])
async def root():
    """Redirect to API documentation."""
    return {
        "message": "AI Sales Agent API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
