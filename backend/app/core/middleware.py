"""
HTTP middleware: per-client rate limiting and security headers.
In-memory rate limiting is per-process — fine for a single instance; swap for
Redis when running multiple replicas.
"""

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

# (method or None for any, path, exact match?, max requests, window seconds) — first match wins
RATE_LIMITS: list[tuple[str | None, str, bool, int, int]] = [
    ("POST", "/api/v1/auth/login", True, 10, 60),
    ("POST", "/api/v1/auth/register", True, 5, 60),
    ("POST", "/api/v1/business/analyze", True, 6, 60),
    ("POST", "/api/v1/discovery/run", True, 6, 60),
    ("POST", "/api/v1/calls/dial", True, 20, 60),
    (None, "/api/v1/voice/", False, 60, 60),
    (None, "/api/v1/twilio/", False, 600, 60),
    (None, "/api/v1/public/", False, 60, 60),
    (None, "/api/v1/", False, 600, 60),
]


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        path = request.url.path.rstrip("/") or "/"
        rule = next((r for r in RATE_LIMITS
                     if (r[0] is None or r[0] == request.method)
                     and (path == r[1].rstrip("/") if r[2] else path.startswith(r[1].rstrip("/")))), None)
        if rule and request.method != "OPTIONS":
            _, prefix, _, limit, window = rule
            forwarded = request.headers.get("x-forwarded-for")
            ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "?")
            key = f"{prefix}|{ip}"
            now = time.monotonic()
            hits = self._hits[key]
            while hits and now - hits[0] > window:
                hits.popleft()
            if len(hits) >= limit:
                return JSONResponse(
                    {"detail": "Too many requests — please slow down."},
                    status_code=429,
                    headers={"Retry-After": str(window)},
                )
            hits.append(now)
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response
