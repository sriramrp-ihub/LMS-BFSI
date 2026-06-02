"""Top-level auth orchestration service."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import AppSettings
from app.core.security import hash_password, hash_token, verify_password
from app.core.security.passwords import validate_password_policy
from app.domain.auth.enums import AuthEventType, AuthOutcome, InstructorStatus, Role, SessionStatus
from app.models.auth import DeviceSession, User
from app.repositories.auth import AuthRepository
from app.schemas.auth import AuthResponse, AuthTokens, MeResponse, SessionRead, UserRead
from app.services.auth.audit_service import AuditService
from app.services.auth.attempt_service import AttemptService
from app.services.auth.email_verification_service import EmailVerificationService
from app.services.auth.password_reset_service import PasswordResetService
from app.services.auth.permission_service import PermissionService
from app.services.auth.session_service import SessionContext, SessionService
from app.services.auth.token_service import TokenService


@dataclass(slots=True)
class AuthPrincipal:
    user_id: str
    role: str
    session_id: str
    token_version: int
    email: str


def _user_read(user: User) -> UserRead:
    return UserRead.model_validate(user, from_attributes=True)


def _session_read(session: DeviceSession) -> SessionRead:
    return SessionRead.model_validate(session, from_attributes=True)


class AuthService:
    def __init__(
        self,
        *,
        repository: AuthRepository,
        token_service: TokenService,
        session_service: SessionService,
        attempt_service: AttemptService,
        audit_service: AuditService,
        email_verification_service: EmailVerificationService,
        password_reset_service: PasswordResetService,
        permission_service: PermissionService,
        settings: AppSettings,
    ):
        self.repository = repository
        self.token_service = token_service
        self.session_service = session_service
        self.attempt_service = attempt_service
        self.audit_service = audit_service
        self.email_verification_service = email_verification_service
        self.password_reset_service = password_reset_service
        self.permission_service = permission_service
        self.settings = settings

    def _commit(self) -> None:
        self.repository.session.commit()

    def _rollback(self) -> None:
        self.repository.session.rollback()

    def _register_user(self, *, email: str, password: str, role: Role, status: str) -> AuthResponse:
        validate_password_policy(password, self.settings.auth_password_min_length)
        if self.repository.get_user_by_email(email) is not None:
            raise ValueError("email already registered")
        user = self.repository.create_user(
            email=email,
            password_hash=hash_password(password),
            role=role.value,
            status=status,
            token_version=1,
            email_verified=False,
        )
        try:
            self.email_verification_service.issue(user)
            self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.REGISTER, outcome=AuthOutcome.SUCCESS)
            self._commit()
            return AuthResponse(user=_user_read(user), verification_required=True)
        except Exception:
            self._rollback()
            raise

    def register_learner(self, *, email: str, password: str) -> AuthResponse:
        return self._register_user(email=email, password=password, role=Role.LEARNER, status=InstructorStatus.EMAIL_UNVERIFIED.value)

    def register_instructor(self, *, email: str, password: str) -> AuthResponse:
        return self._register_user(email=email, password=password, role=Role.INSTRUCTOR, status=InstructorStatus.APPLICATION_SUBMITTED.value)

    def login(self, *, email: str, password: str, context: SessionContext) -> AuthResponse:
        normalized_email = email.strip().lower()
        if not self.attempt_service.check_login_ip(context.ip):
            raise ValueError("login blocked for ip")
        if not self.attempt_service.check_login_user(normalized_email):
            raise ValueError("login blocked for account")

        user = self.repository.get_user_by_email(normalized_email)
        if user is None or not verify_password(password, user.password_hash):
            self.attempt_service.record_login_failure(ip=context.ip, user=normalized_email)
            self.audit_service.record(user_id=user.id if user else None, session_id=None, event_type=AuthEventType.LOGIN_FAIL, outcome=AuthOutcome.FAILURE, ip=context.ip, user_agent=context.user_agent)
            self._commit()
            raise PermissionError("invalid credentials")

        if user.status in {InstructorStatus.REJECTED.value, InstructorStatus.SUSPENDED.value}:
            raise PermissionError("account is not active")
        if user.role != Role.ADMIN.value and not user.email_verified:
            raise PermissionError("email verification required")
        if user.role == Role.INSTRUCTOR.value and user.status != InstructorStatus.APPROVED.value:
            raise PermissionError("instructor approval required")

        refresh_token, refresh_hash = self.token_service.issue_refresh_token()
        session = self.session_service.create_session(
            user=user,
            refresh_hash=refresh_hash,
            ttl_seconds=self.token_service.refresh_ttl_seconds_for_role(user.role),
            context=context,
        )
        access_token, _ = self.token_service.issue_access_token(
            user_id=user.id,
            role=user.role,
            session_id=session.session_id,
            token_version=user.token_version,
        )
        self.attempt_service.clear_login_attempts(ip=context.ip, user=normalized_email)
        self.audit_service.record(user_id=user.id, session_id=session.session_id, event_type=AuthEventType.LOGIN_SUCCESS, outcome=AuthOutcome.SUCCESS, ip=context.ip, user_agent=context.user_agent)
        self._commit()
        return AuthResponse(
            user=_user_read(user),
            tokens=AuthTokens(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=self.token_service.access_ttl_seconds(),
                refresh_expires_in=self.token_service.refresh_ttl_seconds_for_role(user.role),
                session_id=session.session_id,
            ),
        )

    def _ensure_session_and_user(self, principal: AuthPrincipal) -> tuple[User, DeviceSession]:
        user = self.repository.get_user_by_id(principal.user_id)
        if user is None:
            raise ValueError("user not found")
        session = self.repository.get_device_session(principal.session_id)
        if session is None or session.status != SessionStatus.ACTIVE.value:
            raise ValueError("session not active")
        if user.token_version != principal.token_version:
            raise ValueError("token version mismatch")
        return user, session

    def refresh(self, *, refresh_token: str) -> AuthResponse:
        refresh_hash = hash_token(refresh_token)
        session_id = self.session_service.lookup_session_id_by_refresh_hash(refresh_hash)
        if session_id is None:
            raise PermissionError("refresh token invalid")
        if not self.attempt_service.allow_refresh(session=session_id):
            raise ValueError("refresh attempts exceeded")
        session = self.repository.get_device_session(session_id)
        if session is None or session.status != SessionStatus.ACTIVE.value:
            raise PermissionError("session not active")
        user = self.repository.get_user_by_id(session.user_id)
        if user is None:
            raise PermissionError("user not found")
        if session.refresh_hash != refresh_hash:
            self.session_service.revoke_session(session)
            self.audit_service.record(user_id=user.id, session_id=session.session_id, event_type=AuthEventType.SESSION_REVOKED, outcome=AuthOutcome.REVOKED)
            self._commit()
            raise PermissionError("refresh token replay detected")

        new_refresh_token, new_refresh_hash = self.token_service.issue_refresh_token()
        session.refresh_hash = new_refresh_hash
        self.repository.touch_device_session(session)
        self.session_service.sync_cache(session, self.token_service.refresh_ttl_seconds_for_role(user.role), token_version=user.token_version, role=user.role)
        access_token, _ = self.token_service.issue_access_token(user_id=user.id, role=user.role, session_id=session.session_id, token_version=user.token_version)
        self.audit_service.record(user_id=user.id, session_id=session.session_id, event_type=AuthEventType.REFRESH, outcome=AuthOutcome.SUCCESS)
        self._commit()
        return AuthResponse(
            user=_user_read(user),
            tokens=AuthTokens(
                access_token=access_token,
                refresh_token=new_refresh_token,
                expires_in=self.token_service.access_ttl_seconds(),
                refresh_expires_in=self.token_service.refresh_ttl_seconds_for_role(user.role),
                session_id=session.session_id,
            ),
        )

    def logout(self, *, principal: AuthPrincipal) -> None:
        user, session = self._ensure_session_and_user(principal)
        self.session_service.revoke_session(session)
        self.audit_service.record(user_id=user.id, session_id=session.session_id, event_type=AuthEventType.LOGOUT, outcome=AuthOutcome.SUCCESS)
        self._commit()

    def logout_all(self, *, principal: AuthPrincipal) -> None:
        user, _ = self._ensure_session_and_user(principal)
        self.session_service.revoke_all_sessions(user.id)
        user.token_version += 1
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.LOGOUT_ALL, outcome=AuthOutcome.SUCCESS)
        self._commit()

    def verify_email(self, token: str) -> UserRead:
        user = self.email_verification_service.verify(token)
        self._commit()
        return _user_read(user)

    def resend_verification(self, email: str) -> None:
        user = self.repository.get_user_by_email(email)
        if user is None:
            return None
        self.email_verification_service.resend(user)
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.RESEND_VERIFICATION, outcome=AuthOutcome.SUCCESS)
        self._commit()

    def request_password_reset(self, email: str) -> None:
        user = self.repository.get_user_by_email(email)
        if user is None:
            return None
        self.password_reset_service.issue(user)
        self._commit()

    def reset_password(self, token: str, new_password: str) -> UserRead:
        user = self.password_reset_service.reset(token, new_password)
        self.session_service.revoke_all_sessions(user.id)
        self._commit()
        return _user_read(user)

    def me(self, *, principal: AuthPrincipal) -> MeResponse:
        user, _ = self._ensure_session_and_user(principal)
        sessions = [_session_read(session) for session in self.session_service.list_sessions(user)]
        return MeResponse(user=_user_read(user), sessions=sessions)

    def list_sessions(self, *, principal: AuthPrincipal):
        user, _ = self._ensure_session_and_user(principal)
        return [_session_read(session) for session in self.session_service.list_sessions(user)]

    def revoke_session(self, *, principal: AuthPrincipal, session_id: str) -> None:
        user, _ = self._ensure_session_and_user(principal)
        session = self.repository.get_device_session(session_id)
        if session is None or session.user_id != user.id:
            raise ValueError("session not found")
        self.session_service.revoke_session(session)
        self.audit_service.record(user_id=user.id, session_id=session.session_id, event_type=AuthEventType.SESSION_REVOKED, outcome=AuthOutcome.SUCCESS)
        self._commit()

    def approve_instructor(self, *, instructor_id: str, approved_by: str) -> UserRead:
        user = self.repository.get_user_by_id(instructor_id)
        if user is None or user.role != Role.INSTRUCTOR.value:
            raise ValueError("instructor not found")
        self.repository.update_user_status(user, InstructorStatus.APPROVED.value, email_verified=True)
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.INSTRUCTOR_APPROVED, outcome=AuthOutcome.SUCCESS, metadata={"approved_by": approved_by})
        self._commit()
        return _user_read(user)

    def reject_instructor(self, *, instructor_id: str, rejected_by: str, reason: str | None = None) -> UserRead:
        user = self.repository.get_user_by_id(instructor_id)
        if user is None or user.role != Role.INSTRUCTOR.value:
            raise ValueError("instructor not found")
        self.repository.update_user_status(user, InstructorStatus.REJECTED.value)
        self.session_service.revoke_all_sessions(user.id)
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.INSTRUCTOR_REJECTED, outcome=AuthOutcome.SUCCESS, metadata={"rejected_by": rejected_by, "reason": reason})
        self._commit()
        return _user_read(user)

    def suspend_instructor(self, *, instructor_id: str, suspended_by: str, reason: str | None = None) -> UserRead:
        user = self.repository.get_user_by_id(instructor_id)
        if user is None or user.role != Role.INSTRUCTOR.value:
            raise ValueError("instructor not found")
        self.repository.update_user_status(user, InstructorStatus.SUSPENDED.value)
        self.session_service.revoke_all_sessions(user.id)
        user.token_version += 1
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.INSTRUCTOR_SUSPENDED, outcome=AuthOutcome.SUCCESS, metadata={"suspended_by": suspended_by, "reason": reason})
        self._commit()
        return _user_read(user)

    def revoke_access(self, *, user_id: str, revoked_by: str, reason: str | None = None) -> UserRead:
        user = self.repository.get_user_by_id(user_id)
        if user is None:
            raise ValueError("user not found")
        self.session_service.revoke_all_sessions(user.id)
        user.token_version += 1
        self.audit_service.record(user_id=user.id, session_id=None, event_type=AuthEventType.SESSION_REVOKED, outcome=AuthOutcome.SUCCESS, metadata={"revoked_by": revoked_by, "reason": reason})
        self._commit()
        return _user_read(user)

    def authenticate_access_token(self, token: str) -> AuthPrincipal:
        claims = self.token_service.decode_access_token(token)
        user = self.repository.get_user_by_id(str(claims["user_id"]))
        if user is None:
            raise PermissionError("user not found")
        if user.token_version != int(claims["token_version"]):
            raise PermissionError("token version mismatch")
        session = self.repository.get_device_session(str(claims["session_id"]))
        if session is None or session.status != SessionStatus.ACTIVE.value:
            raise PermissionError("session revoked")
        return AuthPrincipal(user_id=user.id, role=user.role, session_id=session.session_id, token_version=user.token_version, email=user.email)
