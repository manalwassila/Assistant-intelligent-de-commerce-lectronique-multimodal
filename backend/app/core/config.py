from functools import lru_cache
from pathlib import Path
from decimal import Decimal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    cors_origins: str = "http://localhost:5175,http://127.0.0.1:5175"
    ai_provider: str = "gemini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    openai_api_key: str | None = None
    openai_model: str = "gpt-6-luna"
    serpapi_api_key: str | None = None
    online_search_country: str = "ma"
    online_search_language: str = "fr"
    admin_email: str | None = None
    admin_password: str | None = None
    admin_session_secret: str | None = None
    admin_cookie_secure: bool = False
    default_delivery_fee_mad: Decimal = Decimal("0")

    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[3] / ".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def active_ai_provider(self) -> str | None:
        provider = self.ai_provider.lower()
        if provider == "openai" and self.openai_api_key:
            return "openai"
        if provider in {"gemini", "auto"} and self.gemini_api_key:
            return "gemini"
        if provider == "auto" and self.openai_api_key:
            return "openai"
        return None


@lru_cache
def get_settings() -> Settings:
    return Settings()
