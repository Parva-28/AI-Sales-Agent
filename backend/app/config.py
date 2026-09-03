"""
Configuration module — loads environment variables for the AI Sales Agent backend.
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    # ── Server ──
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # ── CORS ──
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # ── AI Provider Keys ──
    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    ai_provider: str = "auto"  # auto | gemini | openrouter | groq | openai
    ai_model: str = ""
    database_url: str = ""

    # ── Future: Auth (Phase 3) ──
    jwt_secret: str = "dev-secret-change-in-production"
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""

    # ── Sarvam AI (Voice: STT + TTS) ──
    sarvam_api_key: str = ""
    sarvam_stt_model: str = "saaras:v3"
    sarvam_tts_model: str = "bulbul:v3"
    sarvam_tts_speaker: str = "priya"

    # ── Future: Twilio (Phase 4) ──
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""

    # ── Future: HubSpot (Phase 4) ──
    hubspot_api_key: str = ""

    # ── Future: OpenAI (Phase 4) ──
    openai_api_key: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Singleton settings instance
settings = Settings()
