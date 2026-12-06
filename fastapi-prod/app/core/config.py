"""Typed, validated configuration loaded from environment variables (12-factor style).

Every setting can be overridden with an env var of the same name (case-insensitive),
e.g. DATABASE_URL, JWT_SECRET, ENVIRONMENT. A local `.env` file is read if present.
"""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_DEFAULT_SECRET = "change-me-in-production-this-is-not-secret"  # noqa: S105


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Task API"
    version: str = "0.1.0"
    environment: Literal["local", "test", "staging", "production"] = "local"
    log_level: str = "INFO"

    database_url: str = "sqlite+aiosqlite:///./app.db"
    db_echo: bool = False

    jwt_secret: SecretStr = SecretStr(_INSECURE_DEFAULT_SECRET)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # JSON list in env, e.g. CORS_ORIGINS='["https://app.example.com"]'
    cors_origins: list[str] = []

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @model_validator(mode="after")
    def _refuse_insecure_production(self) -> "Settings":
        # Fail fast at boot rather than run production with a guessable signing key.
        if self.environment in ("staging", "production"):
            if self.jwt_secret.get_secret_value() == _INSECURE_DEFAULT_SECRET:
                raise ValueError("JWT_SECRET must be set outside local/test environments")
            if self.database_url.startswith("sqlite"):
                raise ValueError("Use PostgreSQL (DATABASE_URL) outside local/test environments")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
