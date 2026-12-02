from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated at startup from env vars / .env (fails fast if DATABASE_URL is missing)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str  # e.g. postgresql+asyncpg://app:app@localhost:5432/app
    cors_origin: str = "http://localhost:4200"
    app_version: str = "dev"
    log_level: str = "info"
    log_format: Literal["json", "console"] = "json"

    @field_validator("database_url")
    @classmethod
    def use_async_driver(cls, url: str) -> str:
        """Accept plain postgres:// URLs (as given by Render, Heroku, etc.)."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+asyncpg://" + url.removeprefix(prefix)
        return url
