"""Device session management."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256

from app.adapters.redis import AuthStore
from app.core.config import AppSettings
from app.domain.auth.enums import SessionStatus
from app.models.auth import DeviceSession, User
from app.repositories.auth import AuthRepository


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class SessionContext:
    device_label: str | None = None
    device_hash: str | None = None
    ip: str | None = None
    user_agent: str | None = None


class SessionService:
    def __init__(self, repository: AuthRepository, store: AuthStore, settings: AppSettings):
        self.repository = repository
        self.store = store
        self.settings = settings

    def build_device_hash(self, context: SessionContext) -> str:
        material = "|".join(filter(None, [context.device_label, context.device_hash, context.ip, context.user_agent]))
        return sha256(material.encode("utf-8")).hexdigest()

    def create_session(self, *, user: User, refresh_hash: str, ttl_seconds: int, context: SessionContext) -> DeviceSession:
        device_hash = context.device_hash or self.build_device_hash(context)
        session = self.repository.create_device_session(
            user_id=user.id,
            device_label=context.device_label,
            device_hash=device_hash,
            ip=context.ip,
            refresh_hash=refresh_hash,
            status=SessionStatus.ACTIVE.value,
        )
        self.store.store_session(
            session.session_id,
            user.id,
            {
                "user_id": user.id,
                "device_label": context.device_label,
                "device_hash": device_hash,
                "ip": context.ip,
                "status": SessionStatus.ACTIVE.value,
                "role": user.role,
                "token_version": user.token_version,
                "refresh_hash": refresh_hash,
            },
            ttl_seconds,
        )
        return session

    def lookup_session_id_by_refresh_hash(self, refresh_hash: str) -> str | None:
        return self.store.lookup_session_id_by_refresh_hash(refresh_hash)

    def lookup_session(self, session_id: str) -> DeviceSession | None:
        return self.repository.get_device_session(session_id)

    def list_sessions(self, user: User) -> list[DeviceSession]:
        return self.repository.list_sessions_for_user(user.id)

    def revoke_session(self, session: DeviceSession) -> DeviceSession:
        self.repository.revoke_device_session(session)
        self.store.revoke_session(session.session_id, session.user_id)
        return session

    def revoke_all_sessions(self, user_id: str) -> list[DeviceSession]:
        sessions = self.repository.revoke_all_sessions_for_user(user_id)
        self.store.revoke_user_sessions(user_id)
        return sessions

    def sync_cache(self, session: DeviceSession, ttl_seconds: int, *, token_version: int, role: str) -> None:
        self.store.store_session(
            session.session_id,
            session.user_id,
            {
                "user_id": session.user_id,
                "device_label": session.device_label,
                "device_hash": session.device_hash,
                "ip": session.ip,
                "status": session.status,
                "role": role,
                "token_version": token_version,
                "refresh_hash": session.refresh_hash,
            },
            ttl_seconds,
        )
