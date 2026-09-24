"""
Configuration module — loads environment variables for the AI Sales Agent backend.
"""

import base64
import hashlib
from typing import List

from pydantic_settings import BaseSettings

DEFAULT_JWT_SECRET = "dev-only-insecure-secret-change-before-deploying"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # ── Server ──
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    # Public HTTPS base URL of this backend (ngrok / deployed host). Twilio
    # webhooks and TTS audio URLs are built from it.
    public_base_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"

    # ── CORS ──
    # capacitor://localhost = iOS app, https://localhost = Android app (androidScheme https)
    cors_origins: str = "http://localhost:5173,http://localhost:3000,capacitor://localhost,https://localhost,http://localhost"

    # ── Database ── (SQLite locally; set a postgresql+asyncpg:// URL in production)
    database_url: str = "sqlite+aiosqlite:///./ai_sales_agent.db"

    # ── Auth & Security ──
    jwt_secret: str = DEFAULT_JWT_SECRET
    # Access tokens are short-lived and carry a session id; the session in the
    # database decides whether they still work, so signing out takes effect at once.
    access_token_minutes: int = 60
    # How long a signed-in session can be refreshed before asking for the password again.
    session_days: int = 30
    # A session unused for this long is dropped even if it has not expired.
    session_idle_days: int = 7
    # Fernet key for encrypting stored secrets (tenant Twilio credentials).
    # Derived from jwt_secret when unset.
    encryption_key: str = ""
    trial_days: int = 14
    # Comma-separated emails that are platform administrators on registration.
    platform_admin_emails: str = ""

    # ── AI Provider Keys ──
    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    ai_provider: str = "auto"  # auto | gemini | openrouter | groq | openai
    ai_model: str = ""

    # ── Sarvam AI (Voice: STT + TTS) ──
    sarvam_api_key: str = ""
    sarvam_stt_model: str = "saaras:v3"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "priya"
    # How long a phone-call webhook may take in total before it gives up on making its
    # own speech and answers in the telephony provider's voice. Twilio hangs up on a slow
    # reply — about five seconds, measured on a trial account — and a call in a plainer
    # voice beats a dropped call.
    voice_reply_budget_seconds: float = 4.0

    # ── Twilio (platform-provided calling) ──
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    # Numbers the platform's own Twilio account may ring, comma-separated E.164. On a public
    # deployment anyone can register, so keep this to phones that agreed to be called.
    # Empty = no restriction. Workspaces using their own Twilio account are not limited.
    platform_call_allowlist: str = ""

    # ── Discovery sources (optional keys unlock extra connectors) ──
    tavily_api_key: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    x_bearer_token: str = ""
    sam_gov_api_key: str = ""
    discovery_interval_hours: int = 6

    # ── Billing (Stripe Checkout; plan changes apply directly when unset) ──
    stripe_secret_key: str = ""
    billing_currency: str = "usd"
    # Without Stripe, an operator who bills customers by invoice can let paid plan
    # changes apply straight away. Every such change is audited as "invoice" and the
    # UI says no card was charged. Off by default: plan changes are then blocked.
    manual_billing: bool = False

    # ── Abuse limits ──
    # Judges and teammates share one NAT address, so the velocity rule must not lock
    # them out; it stays a spend cap against genuine abuse.
    signup_alert_per_ip_per_day: int = 10
    signup_block_per_ip_per_day: int = 50

    # ── Campaign engine ──
    run_scheduler: bool = True
    campaign_tick_seconds: int = 30
    # Retrying a call placed outside a campaign ("Call now"). Campaign calls follow
    # the campaign's own max_attempts / retry_interval_minutes instead.
    call_retry_minutes: int = 120
    call_max_attempts: int = 3
    max_concurrent_calls_per_tenant: int = 3

    # ── Call-drop recovery (email re-engagement) ──
    # A prospect who answers and hangs up inside this many seconds without
    # speaking is treated as an immediate disconnect rather than a no-answer.
    # Per-campaign settings override every default below.
    recovery_enabled: bool = True
    recovery_disconnect_seconds: int = 12
    recovery_initial_delay_minutes: int = 2
    recovery_followup_hours: int = 24
    recovery_max_followups: int = 3
    recovery_reply_confidence: float = 0.75
    # Resend: outbound send, inbound replies and delivery events.
    resend_api_key: str = ""
    resend_from_email: str = ""
    resend_from_name: str = ""
    resend_reply_to: str = ""
    resend_webhook_secret: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def platform_admin_email_list(self) -> List[str]:
        return [e.strip().lower() for e in self.platform_admin_emails.split(",") if e.strip()]

    @property
    def fernet_key(self) -> bytes:
        if self.encryption_key:
            return self.encryption_key.encode()
        digest = hashlib.sha256(self.jwt_secret.encode()).digest()
        return base64.urlsafe_b64encode(digest)

    @property
    def platform_call_allowlist_digits(self) -> set[str]:
        return {"".join(ch for ch in n if ch.isdigit()) for n in self.platform_call_allowlist.split(",") if n.strip()}

    @property
    def twilio_configured(self) -> bool:
        return bool(self.twilio_account_sid and self.twilio_auth_token and self.twilio_phone_number)

    @property
    def email_configured(self) -> bool:
        return bool(self.resend_api_key and self.resend_from_email)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


settings = Settings()
