"""Email verification token lifecycle."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.adapters.email import EmailAdapter
from app.core.security import generate_opaque_token, hash_token
from app.domain.auth.enums import AuthEventType, AuthOutcome, InstructorStatus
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


class EmailVerificationService:
    def __init__(self, repository: AuthRepository, email_adapter: EmailAdapter, audit_service: AuditService, attempt_service: AttemptService):
        self.repository = repository
        self.email_adapter = email_adapter
        self.audit_service = audit_service
        self.attempt_service = attempt_service

    def issue(self, user: User, *, expires_minutes: int = 24 * 60) -> str:
        token = generate_opaque_token()
        self.repository.create_email_verification_token(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=_utcnow() + timedelta(minutes=expires_minutes),
        )
        self.email_adapter.send_verification_email(user.email, token, expires_minutes)
        return token

    def verify(self, token: str) -> User:
        token_record = self.repository.get_email_verification_token_by_hash(hash_token(token))
        if token_record is None or token_record.used_at is not None or _as_aware_utc(token_record.expires_at) < _utcnow():
            raise ValueError("invalid or expired verification token")
        user = self.repository.get_user_by_id(token_record.user_id)
        if user is None:
            raise ValueError("invalid verification token")
        self.repository.mark_email_verification_used(token_record)
        if user.role == "INSTRUCTOR" and user.status == InstructorStatus.APPLICATION_SUBMITTED.value:
            self.repository.update_user_status(user, InstructorStatus.PENDING_REVIEW.value, email_verified=True)
        else:
            self.repository.update_user_status(user, user.status, email_verified=True)
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.EMAIL_VERIFIED, outcome=AuthOutcome.SUCCESS)
        return user

    def resend(self, user: User) -> str:
        if not self.attempt_service.allow_email_verification(user=user.email):
            raise ValueError("verification attempts exceeded")
        return self.issue(user)
