from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "Pierrick Coaching"
    debug: bool = False

    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"
    anthropic_max_tokens: int = 1024

    # Telegram
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""

    # Database
    database_url: str = "sqlite+aiosqlite:///./iron_coach.db"

    # Server
    base_url: str = "http://localhost:8000"

    # Email (Gmail SMTP)
    gmail_address: str = ""
    gmail_app_password: str = ""
    coach_email_recipient: str = ""  # adresse qui reçoit les programmes
    # Email (Resend)
    resend_api_key: str = ""
    
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()