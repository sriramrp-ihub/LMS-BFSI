"""Brute-force and attempt tracking service."""

from __future__ import annotations

from dataclasses import dataclass

from app.adapters.redis import AuthStore
from app.core.config import AppSettings


@dataclass(slots=True)
class AttemptResult:
    allowed: bool
    count: int
    limit: int


class AttemptService:
    def __init__(self, store: AuthStore, settings: AppSettings):
        self.store = store
        self.settings = settings

    def check_login_ip(self, ip: str | None) -> bool:
        if ip is None:
            return True
        return self.store.get_counter(f"login_attempt_ip:{ip}") < self.settings.auth_login_ip_limit

    def check_login_user(self, user: str) -> bool:
        return self.store.get_counter(f"login_attempt_user:{user}") < self.settings.auth_login_user_limit

    def record_login_failure(self, *, ip: str | None, user: str | None) -> None:
        if ip is not None:
            self.store.increment_counter(f"login_attempt_ip:{ip}", self.settings.auth_login_ip_window_minutes * 60)
        if user is not None:
            self.store.increment_counter(f"login_attempt_user:{user}", self.settings.auth_login_user_window_minutes * 60)

    def allow_password_reset(self, *, user: str) -> bool:
        return self.store.increment_counter(f"password_reset_attempt:{user}", self.settings.auth_password_reset_window_minutes * 60) <= self.settings.auth_password_reset_limit

    def allow_email_verification(self, *, user: str) -> bool:
        return self.store.increment_counter(f"verify_attempt:{user}", self.settings.auth_password_reset_window_minutes * 60) <= self.settings.auth_password_reset_limit

    def allow_refresh(self, *, session: str) -> bool:
        return self.store.increment_counter(f"refresh_attempt:{session}", self.settings.auth_refresh_window_minutes * 60) <= self.settings.auth_refresh_limit

    def clear_login_attempts(self, *, ip: str | None, user: str | None) -> None:
        if ip is not None:
            self.store.clear_counter(f"login_attempt_ip:{ip}")
        if user is not None:
            self.store.clear_counter(f"login_attempt_user:{user}")
