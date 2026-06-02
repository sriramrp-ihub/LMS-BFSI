"""Typed environment settings for the INFRA v1 scaffold."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="BFSI AI LMS")
    app_env: Literal["dev", "staging", "prod"] = Field(default="dev")
    database_url: str = Field(default="postgresql+psycopg2://bfsi:bfsi@postgres:5432/bfsi_lms")
    postgres_db: str = Field(default="bfsi_lms")
    postgres_user: str = Field(default="bfsi")
    postgres_password: str = Field(default="bfsi")
    redis_url: str = Field(default="redis://redis:6379/0")
    qdrant_url: str = Field(default="http://qdrant:6333")
    minio_endpoint: str = Field(default="http://minio:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin")
    celery_broker_url: str = Field(default="redis://redis:6379/1")
    celery_result_backend: str = Field(default="redis://redis:6379/2")
    jwt_secret: str = Field(default="change-me")
    email_config: str = Field(default="{}")
    auth_access_token_ttl_minutes: int = Field(default=15)
    auth_refresh_ttl_learner_days: int = Field(default=7)
    auth_refresh_ttl_instructor_days: int = Field(default=3)
    auth_refresh_ttl_admin_hours: int = Field(default=12)
    auth_password_min_length: int = Field(default=12)
    auth_login_ip_limit: int = Field(default=5)
    auth_login_ip_window_minutes: int = Field(default=15)
    auth_login_user_limit: int = Field(default=10)
    auth_login_user_window_minutes: int = Field(default=60)
    auth_password_reset_limit: int = Field(default=3)
    auth_password_reset_window_minutes: int = Field(default=60)
    auth_refresh_limit: int = Field(default=30)
    auth_refresh_window_minutes: int = Field(default=1)
    auth_private_key_pem: str | None = Field(default=None)
    auth_public_key_pem: str | None = Field(default=None)
    auth_cookie_name: str = Field(default="refresh_token")
    auth_cookie_secure: bool = Field(default=False)
    auth_cookie_samesite: str = Field(default="lax")
    frontend_origin: str = Field(default="http://localhost:3040")

    @property
    def env_file_path(self) -> Path:
        return Path(__file__).resolve().parents[4] / "env" / f".env.{self.app_env}"


@lru_cache(maxsize=1)
def _cached_settings(env_file: str | None = None) -> AppSettings:
    return AppSettings(_env_file=env_file)
