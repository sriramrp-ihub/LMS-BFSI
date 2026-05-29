"""Password reset token lifecycle."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.adapters.email import EmailAdapter
from app.core.security import generate_opaque_token, hash_password, hash_token
from app.core.security.passwords import validate_password_policy
from app.domain.auth.enums import AuthEventType, AuthOutcome
from app.models.auth import User
from app.repositories.auth import AuthRepository
from app.services.auth.audit_service import AuditService
from app.services.auth.attempt_service import AttemptService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class PasswordResetService:
    def __init__(self, repository: AuthRepository, email_adapter: EmailAdapter, audit_service: AuditService, attempt_service: AttemptService, password_min_length: int):
        self.repository = repository
        self.email_adapter = email_adapter
        self.audit_service = audit_service
        self.attempt_service = attempt_service
        self.password_min_length = password_min_length

    def issue(self, user: User, *, expires_minutes: int = 60) -> str:
        if not self.attempt_service.allow_password_reset(user=user.email):
            raise ValueError("password reset attempts exceeded")
        token = generate_opaque_token()
        self.repository.create_password_reset_token(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=_utcnow() + timedelta(minutes=expires_minutes),
        )
        self.email_adapter.send_password_reset_email(user.email, token, expires_minutes)
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.REQUEST_RESET, outcome=AuthOutcome.SUCCESS)
        return token

    def reset(self, token: str, new_password: str) -> User:
        validate_password_policy(new_password, self.password_min_length)
        token_record = self.repository.get_password_reset_token_by_hash(hash_token(token))
        if token_record is None or token_record.used_at is not None or _as_aware_utc(token_record.expires_at) < _utcnow():
            raise ValueError("invalid or expired password reset token")
        user = self.repository.get_user_by_id(token_record.user_id)
        if user is None:
            raise ValueError("invalid password reset token")
        self.repository.update_user_password(user, hash_password(new_password))
        self.repository.mark_password_reset_used(token_record)
        self.repository.increment_token_version(user)
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.PASSWORD_RESET, outcome=AuthOutcome.SUCCESS)
        return user
