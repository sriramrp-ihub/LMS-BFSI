"""Audit logging service."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.auth.enums import AuthEventType, AuthOutcome
from app.repositories.auth import AuthRepository


@dataclass(slots=True)
class AuditService:
    repository: AuthRepository

    def record(
        self,
        *,
        user_id: str | None = None,
        session_id: str | None = None,
        event_type: str | AuthEventType,
        outcome: str | AuthOutcome,
        ip: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> None:
        event_value = event_type.value if isinstance(event_type, AuthEventType) else event_type
        outcome_value = outcome.value if isinstance(outcome, AuthOutcome) else outcome
        self.repository.create_audit_log(
            user_id=user_id,
            session_id=session_id,
            event_type=str(event_value),
            outcome=str(outcome_value),
            ip=ip,
            user_agent=user_agent,
            metadata=metadata,
        )
