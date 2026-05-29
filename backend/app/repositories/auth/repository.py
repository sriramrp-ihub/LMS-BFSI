"""SQLAlchemy-backed auth repository."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.auth.enums import SessionStatus
from app.models.auth import AuditLog, DeviceSession, EmailVerificationToken, PasswordResetToken, Permission, RolePermission, User


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuthRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_user(
        self,
        *,
        email: str,
        password_hash: str,
        role: str,
        status: str,
        token_version: int = 1,
        email_verified: bool = False,
        created_by: str | None = None,
        updated_by: str | None = None,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role,
            status=status,
            token_version=token_version,
            email_verified=email_verified,
            created_by=created_by,
            updated_by=updated_by,
        )
        self.session.add(user)
        self.session.flush()
        return user

    def get_user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email.strip().lower()))

    def get_user_by_id(self, user_id: str) -> User | None:
        return self.session.get(User, str(user_id))

    def increment_token_version(self, user: User) -> User:
        user.token_version += 1
        user.updated_at = _utcnow()
        self.session.flush()
        return user

    def update_user_status(self, user: User, status: str, *, email_verified: bool | None = None) -> User:
        user.status = status
        if email_verified is not None:
            user.email_verified = email_verified
        user.updated_at = _utcnow()
        self.session.flush()
        return user

    def update_user_password(self, user: User, password_hash: str) -> User:
        user.password_hash = password_hash
        user.updated_at = _utcnow()
        self.session.flush()
        return user

    def create_permission(self, name: str, description: str | None = None) -> Permission:
        permission = Permission(name=name, description=description)
        self.session.add(permission)
        self.session.flush()
        return permission

    def get_permission_by_name(self, name: str) -> Permission | None:
        return self.session.scalar(select(Permission).where(Permission.name == name))

    def assign_permission_to_role(self, role: str, permission: Permission) -> RolePermission:
        assignment = RolePermission(role=role, permission_id=permission.id)
        self.session.add(assignment)
        self.session.flush()
        return assignment

    def list_permissions_for_role(self, role: str) -> list[Permission]:
        statement = select(Permission).join(RolePermission).where(RolePermission.role == role)
        return list(self.session.scalars(statement).all())

    def create_device_session(
        self,
        *,
        user_id: str,
        device_label: str | None,
        device_hash: str,
        ip: str | None,
        refresh_hash: str,
        status: str = SessionStatus.ACTIVE.value,
    ) -> DeviceSession:
        session = DeviceSession(
            user_id=str(user_id),
            device_label=device_label,
            device_hash=device_hash,
            ip=ip,
            refresh_hash=refresh_hash,
            status=status,
            last_active=_utcnow(),
        )
        self.session.add(session)
        self.session.flush()
        return session

    def get_device_session(self, session_id: str) -> DeviceSession | None:
        return self.session.get(DeviceSession, str(session_id))

    def list_sessions_for_user(self, user_id: str) -> list[DeviceSession]:
        statement = select(DeviceSession).where(DeviceSession.user_id == str(user_id)).order_by(DeviceSession.created_at.desc())
        return list(self.session.scalars(statement).all())

    def revoke_device_session(self, session: DeviceSession, revoked_at: datetime | None = None) -> DeviceSession:
        session.status = SessionStatus.REVOKED.value
        session.revoked_at = revoked_at or _utcnow()
        session.last_active = _utcnow()
        self.session.flush()
        return session

    def revoke_all_sessions_for_user(self, user_id: str, revoked_at: datetime | None = None) -> list[DeviceSession]:
        sessions = self.list_sessions_for_user(user_id)
        for session in sessions:
            session.status = SessionStatus.REVOKED.value
            session.revoked_at = revoked_at or _utcnow()
            session.last_active = _utcnow()
        self.session.flush()
        return sessions

    def touch_device_session(self, session: DeviceSession) -> DeviceSession:
        session.last_active = _utcnow()
        self.session.flush()
        return session

    def create_audit_log(
        self,
        *,
        user_id: str | None,
        session_id: str | None,
        event_type: str,
        outcome: str,
        ip: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> AuditLog:
        audit_log = AuditLog(
            user_id=user_id,
            session_id=session_id,
            event_type=event_type,
            outcome=outcome,
            ip=ip,
            user_agent=user_agent,
            event_metadata=metadata,
        )
        self.session.add(audit_log)
        self.session.flush()
        return audit_log

    def create_email_verification_token(self, *, user_id: str, token_hash: str, expires_at: datetime, used_at: datetime | None = None) -> EmailVerificationToken:
        token = EmailVerificationToken(user_id=str(user_id), token_hash=token_hash, expires_at=expires_at, used_at=used_at)
        self.session.add(token)
        self.session.flush()
        return token

    def get_email_verification_token_by_hash(self, token_hash: str) -> EmailVerificationToken | None:
        return self.session.scalar(select(EmailVerificationToken).where(EmailVerificationToken.token_hash == token_hash))

    def get_latest_email_verification_token_for_user(self, user_id: str) -> EmailVerificationToken | None:
        statement = select(EmailVerificationToken).where(EmailVerificationToken.user_id == str(user_id)).order_by(EmailVerificationToken.created_at.desc())
        return self.session.scalar(statement)

    def mark_email_verification_used(self, token: EmailVerificationToken) -> EmailVerificationToken:
        token.used_at = _utcnow()
        self.session.flush()
        return token

    def create_password_reset_token(self, *, user_id: str, token_hash: str, expires_at: datetime, used_at: datetime | None = None) -> PasswordResetToken:
        token = PasswordResetToken(user_id=str(user_id), token_hash=token_hash, expires_at=expires_at, used_at=used_at)
        self.session.add(token)
        self.session.flush()
        return token

    def get_password_reset_token_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        return self.session.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))

    def get_latest_password_reset_token_for_user(self, user_id: str) -> PasswordResetToken | None:
        statement = select(PasswordResetToken).where(PasswordResetToken.user_id == str(user_id)).order_by(PasswordResetToken.created_at.desc())
        return self.session.scalar(statement)

    def mark_password_reset_used(self, token: PasswordResetToken) -> PasswordResetToken:
        token.used_at = _utcnow()
        self.session.flush()
        return token
