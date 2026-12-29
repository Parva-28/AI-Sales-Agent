"""
Configuration module — loads environment variables for the AI Sales Agent backend.
"""

import base64
import hashlib
from typing import List, Optional

from pydantic_settings import BaseSettings

DEFAULT_JWT_SECRET = "dev-only-insecure-secret-change-before-deploying"
# Where the Capacitor shells serve the app from: Android (androidScheme https) and iOS.
NATIVE_APP_ORIGINS = ("https://localhost", "capacitor://localhost")


def split_keys(*values: str) -> List[str]:
    """Every key in comma-separated settings, in order, each once."""
    return list(dict.fromkeys(k.strip() for v in values for k in (v or "").split(",") if k.strip()))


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
    # Key chaining: several keys per provider, comma-separated, used in turn; a key that is
    # rate-limited or rejected rests while the next answers (services/key_pool.py). Any key
    # in the single-key variable above is used too.
    gemini_api_keys: str = ""
    openrouter_api_keys: str = ""
    groq_api_keys: str = ""
    openai_api_keys: str = ""
    ai_provider: str = "auto"  # auto | gemini | openrouter | groq | openai
    ai_model: str = ""
    # Providers to try in turn, best first, e.g. "groq,openrouter,gemini". Empty keeps the
    # built-in order. The fast order is for work a person is waiting on as it happens (the
    # agent's reply on a live call, Ask KHOJ); it falls back to the first order when empty.
    ai_provider_order: str = ""
    ai_fast_provider_order: str = ""
    # OpenRouter models to try in turn, comma-separated (default openai/gpt-4o-mini).
    openrouter_models: str = ""

    # ── Sarvam AI (Voice: STT + TTS) ──
    sarvam_api_key: str = ""
    sarvam_api_keys: str = ""  # several, comma-separated, used in turn like the AI keys
    sarvam_stt_model: str = "saaras:v3"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "priya"
    # How long a phone-call webhook may take in total before it gives up on making its
    # own speech and answers in the telephony provider's voice. Twilio hangs up on a slow
    # reply — about five seconds, measured on a trial account — and a call in a plainer
    # voice beats a dropped call.
    voice_reply_budget_seconds: float = 4.0
    # Speech recognition that can hear a prospect change language mid-call: Twilio
    # <Gather> with Deepgram nova-3 in its "multi" mode (English, Hindi, Spanish, French,
    # German, Portuguese on our list), and Sarvam's automatic language detection on
    # browser test calls. Off: recognition stays in the call's current language only.
    multilingual_stt: bool = True
    # Twilio refuses speechTimeout="auto" once a speech model is named, so the pause
    # that ends an utterance is set in whole seconds.
    multilingual_speech_timeout_seconds: int = 1
    # Speech the phone recognizer is less sure of than this, and that is only a word or two, is
    # not taken as an answer: the agent asks the prospect to say it again. Twilio's Confidence is
    # about the words, not the language, so this never switches the call's language.
    speech_min_confidence: float = 0.5

    # ── Twilio (platform-provided calling) ──
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    # Numbers the platform's own Twilio account may ring, comma-separated E.164. On a public
    # deployment anyone can register, so keep this to phones that agreed to be called.
    # Empty = no restriction. Workspaces using their own Twilio account are not limited.
    platform_call_allowlist: str = ""
    # Hold calls over Twilio Conversation Relay (a WebSocket: the caller can interrupt)
    # instead of <Gather> (one webhook per utterance). English and Hindi only; every other
    # language, and any session that fails, uses <Gather>. Twilio must have the feature
    # switched on for the account, and it speaks in Twilio's voices, not Sarvam's.
    conversation_relay_enabled: bool = False

    # ── Discovery sources (optional keys unlock extra connectors) ──
    tavily_api_key: str = ""
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    x_bearer_token: str = ""
    sam_gov_api_key: str = ""
    discovery_interval_hours: int = 6

    # ── Contact discovery (missing email/phone) ──
    # Hunter.io is an optional email fallback, used only when the company website
    # yields no email. Free plan: 50 credits a month, 1 credit per email returned.
    # Empty = never called; website scraping works without it.
    hunter_api_key: str = ""
    # Emails a Hunter domain search may return (each one costs a credit).
    hunter_domain_search_limit: int = 2
    # Hunter's own 0-100 confidence below which its email is kept for review
    # instead of being written to the lead.
    hunter_min_score: int = 70
    # Pages the Website Contact Scraper reads per site: homepage, contact, about,
    # team and footer links. Kept small so one lead cannot crawl a whole site.
    contact_scrape_max_pages: int = 6
    # How long a site's scrape is reused for other leads of the same company.
    contact_scrape_cache_hours: int = 24
    # Queue contact discovery automatically when a lead is saved (discovered,
    # imported, added by hand, from a CRM or the API) without an email or phone.
    # False: only the "Find missing contacts" buttons start it.
    contact_discovery_on_save: bool = True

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

    # ── Deployment model ──
    # An always-on host (Docker, Render, a local uvicorn) runs the in-process
    # APScheduler and can migrate on boot. A serverless host cannot: the process
    # only exists during a request, so the jobs are triggered by cron hitting
    # /cron/* instead, and migrations run as a deploy step. Set both to false
    # there; the job bodies and their database leases are identical either way.
    run_scheduler: bool = True
    run_migrations_on_startup: bool = True
    # Write and voice a call's first line while the phone rings (services/call_opening.py).
    # It needs the process that dialled to still be alive when the call is answered, so it
    # follows RUN_SCHEDULER unless set: a local server that leaves the scheduler to another
    # instance is still long-lived and should set this true.
    prepare_call_openings: Optional[bool] = None
    # Start work the moment it is asked for, in this process, instead of leaving it
    # for the next background tick: a discovery run from the screen, a call's
    # analysis. Needs a process that stays alive to finish it; follows RUN_SCHEDULER
    # unless set. A local server that leaves the scheduler to another instance is
    # still long-lived and should set this true, or a run it starts never moves.
    in_process_work: Optional[bool] = None
    # Shared secret for the cron endpoints. Empty means they are switched off,
    # which is the right default for a host whose scheduler runs in-process.
    cron_secret: str = ""
    # A direct (non-pooled) URL for Alembic. Transaction-pooled connections
    # cannot run the DDL and advisory work a migration needs. Falls back to
    # database_url when unset.
    direct_database_url: str = ""
    # Serverless instances each open their own pool, so a handful of concurrent
    # invocations can exhaust a Postgres connection limit. Keep it small there.
    db_pool_size: int = 5
    db_max_overflow: int = 5
    # Set true when the database is reached through a transaction-mode pooler
    # (pgBouncer, Neon's -pooler host, Supabase's 6543 port): asyncpg must then
    # stop preparing statements, which such poolers cannot keep across requests.
    db_pooled_connection: bool = False

    # ── Campaign engine ──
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
    # 0 sends the first email on the next recovery tick, within a minute of the hang-up.
    recovery_initial_delay_minutes: int = 0
    recovery_followup_hours: int = 24
    recovery_max_followups: int = 3
    recovery_reply_confidence: float = 0.75
    # Answer a prospect's question automatically when it can be answered from the
    # tenant's approved BusinessProfile knowledge alone. Every answer still has to
    # clear the sensitive-topic, grounding, confidence and claim filters in
    # services/faq_answer.py; anything that does not goes to a person, which is
    # what happened to every question before this existed. Set false to restore
    # that behaviour for the whole platform.
    recovery_faq_autoanswer: bool = True
    # Resend: outbound send, inbound replies and delivery events.
    resend_api_key: str = ""
    resend_from_email: str = ""
    resend_from_name: str = ""
    resend_reply_to: str = ""
    resend_webhook_secret: str = ""

    # ── Human handoff: booking link by SMS (SMSGate) + Calendly ──
    # SMSGate relays SMS through an Android phone's SIM. Credentials stay on the
    # backend; the frontend only ever sees the booking page's own token.
    smsgate_enabled: bool = False
    smsgate_base_url: str = "https://api.sms-gate.app/3rdparty/v1"
    smsgate_username: str = ""
    smsgate_password: str = ""
    smsgate_device_id: str = ""
    # How long the gateway may hold a message before giving up on it. A booking
    # link that arrives hours after the call is confusing, so keep it short.
    smsgate_ttl_seconds: int = 7200
    # Replies (STOP) reach us only as the phone's signed `sms:received` webhook:
    # SMSGate's inbox API does not exist in Cloud mode. This is the key shown in
    # the app under Settings -> Webhooks -> Signing Key.
    smsgate_webhook_signing_key: str = ""
    # A follow-up call waits unless the gateway phone was seen this recently: a
    # STOP sitting on an offline phone has not reached us yet.
    smsgate_max_silence_minutes: int = 60
    # Dual-SIM gateway phone: send from this SIM (1 or 2) and treat only replies
    # received on it as answers to our texts. 0 leaves the phone's default SIM.
    smsgate_sim_number: int = 0
    # Calendly read API (Personal Access Token). Webhooks are not used, so the
    # free plan works: bookings are verified by reading the API.
    calendly_token: str = ""
    calendly_event_type_url: str = ""
    calendly_api_base: str = "https://api.calendly.com"
    # Automatic follow-up calls stay off until STOP replies are proven to reach
    # this server on the real gateway phone. Links, texts and booking checks
    # work either way.
    booking_followup_enabled: bool = False
    # A workspace may override both of these in Settings -> Calling.
    booking_followup_minutes: int = 1440
    booking_max_followup_calls: int = 1
    booking_link_expiry_days: int = 14

    # ── Missed-call follow-up and callback scheduling (India) ──
    # Unsuccessful automatic calls are retried after these waits, only inside the
    # calling hours below, at most `followup_max_attempts_per_day` automatic calls
    # per lead per local day. Voicemail keeps the campaign/"Call now" retry policy.
    followup_enabled: bool = True
    # Stops every automatic dialler (campaigns, retries, requested callbacks, booking
    # follow-ups); "Call now" still works. On by default until the Twilio account is
    # restored: set AUTOMATIC_CALLS_PAUSED=false to resume. While paused, retries and
    # callbacks overdue by more than `followup_stale_after_minutes` are expired, so
    # resuming never fires a backlog in one burst.
    automatic_calls_paused: bool = True
    followup_stale_after_minutes: int = 60
    followup_timezone: str = "Asia/Kolkata"
    followup_call_window_start: str = "09:00"
    followup_call_window_end: str = "19:00"
    # The calling hours apply every day unless this is set.
    followup_weekdays_only: bool = False
    followup_busy_retry_minutes: int = 15
    followup_no_answer_retry_minutes: int = 30
    followup_unreachable_retry_minutes: int = 60
    followup_max_attempts_per_day: int = 3
    # One email and one SMS per unsuccessful attempt, each only when that channel
    # is configured and the lead has not opted out of it.
    followup_email_enabled: bool = True
    followup_sms_enabled: bool = True
    # Where replies to follow-up emails go (a person reads them). Falls back to
    # RESEND_REPLY_TO, then to the sending address.
    followup_reply_to: str = ""
    # Signs messages when a workspace has no company name.
    followup_default_company: str = "Khoj AI"
    # Let the AI read an SMS reply the fixed rules could not. It only fills a
    # validated structure; code decides what happens.
    followup_sms_ai_parse: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        # The Android and iOS apps are the web app served from inside the phone, at
        # these origins. A deployment's CORS_ORIGINS usually lists only its website,
        # which left the apps unable to sign in (seen 26 Sep 2026: preflight 400).
        # Safe to always allow: the API sends no cookies (allow_credentials=False).
        return origins + [o for o in NATIVE_APP_ORIGINS if o not in origins]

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
    def runs_work_in_process(self) -> bool:
        return self.run_scheduler if self.in_process_work is None else self.in_process_work

    @property
    def prepares_call_openings(self) -> bool:
        return self.runs_work_in_process if self.prepare_call_openings is None else self.prepare_call_openings

    @property
    def twilio_configured(self) -> bool:
        return bool(self.twilio_account_sid and self.twilio_auth_token and self.twilio_phone_number)

    @property
    def email_configured(self) -> bool:
        return bool(self.resend_api_key and self.resend_from_email)

    @property
    def sms_configured(self) -> bool:
        return bool(self.smsgate_enabled and self.smsgate_base_url and self.smsgate_username and self.smsgate_password)

    @property
    def calendly_configured(self) -> bool:
        return bool(self.calendly_token)

    @property
    def sarvam_keys(self) -> List[str]:
        return split_keys(self.sarvam_api_keys, self.sarvam_api_key)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


settings = Settings()
