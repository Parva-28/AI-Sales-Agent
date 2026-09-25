"""
HTTP middleware: per-client rate limiting and security headers.

Two tiers, on purpose. The in-memory counter runs first on every limited route:
it is free, it needs no database round trip, and it rejects an obvious flood
before anything else happens. It is per-process, so with several instances it is
only ever an approximation — which is why it is not the last word.

The routes in `ratelimit.SHARED_LIMITS` are the ones where the limit is the
control rather than a courtesy: the sign-in route an attacker grinds against,
and the routes that spend money on a model run or a phone call. Those are then
counted again in a row every instance shares, and that count is what decides.
"""

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.ratelimit import SHARED_LIMITS, check

# (method or None for any, path, exact match?, max requests, window seconds) — first match wins
RATE_LIMITS: list[tuple[str | None, str, bool, int, int]] = [
    ("POST", "/api/v1/auth/login", True, 10, 60),
    ("POST", "/api/v1/auth/register", True, 5, 60),
    ("POST", "/api/v1/business/analyze", True, 6, 60),
    ("POST", "/api/v1/discovery/run", True, 6, 60),
    ("POST", "/api/v1/calls/dial", True, 20, 60),
    (None, "/api/v1/voice/", False, 60, 60),
    (None, "/api/v1/twilio/", False, 600, 60),
    # The booking page is public; each prospect loads it a handful of times.
    (None, "/api/v1/public/booking/", False, 30, 60),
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
                return self._refuse(window)
            hits.append(now)

            # For the routes where the limit protects money or an account, this
            # instance's own count is not authoritative. Ask the shared counter,
            # which every instance increments, and let that decide.
            shared = SHARED_LIMITS.get(f"{request.method} {path}")
            if shared:
                shared_limit, shared_window = shared
                allowed, _count = await check(f"{request.method} {path}|{ip}",
                                              shared_limit, shared_window)
                if not allowed:
                    return self._refuse(shared_window)
        return await call_next(request)

    @staticmethod
    def _refuse(window: int) -> JSONResponse:
        return JSONResponse(
            {"detail": "Too many requests — please slow down."},
            status_code=429,
            headers={"Retry-After": str(window)},
        )


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response
