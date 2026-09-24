"""
Vercel entrypoint for the FastAPI API.

Vercel's Python runtime imports this module and serves whatever ASGI callable is
named `app`. There is no uvicorn and no `__main__` here: the platform owns the
server, this file owns nothing but the import path.

`backend/` is not a package on the default path — the repository keeps the API
under it so the frontend can own the root — so it is added before importing.
"""

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402  — the path has to be set first

__all__ = ["app"]
