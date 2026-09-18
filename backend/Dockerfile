FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
# Schema migrations run at startup, so the scripts must ship with the image.
COPY alembic.ini ./alembic.ini
COPY migrations ./migrations

# A single worker keeps the in-process campaign scheduler and rate limiter
# consistent; scale out by moving the scheduler to its own process first.
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
