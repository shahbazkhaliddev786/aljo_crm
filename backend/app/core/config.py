from datetime import timedelta
from functools import lru_cache

from pydantic import PostgresDsn, RedisDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a local `.env` file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Aljo CRM API"
    database_url: PostgresDsn = PostgresDsn(
        "postgresql+psycopg://postgres:postgres@localhost:5432/aljo_crm"
    )
    redis_url: RedisDsn = RedisDsn("redis://localhost:6379/0")
    session_lifetime: timedelta = timedelta(days=30)
    # Only turn this off for local development over plain HTTP.
    cookie_secure: bool = True
    # Set as a JSON list, for example CORS_ORIGINS='["https://app.example.com"]'.
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
