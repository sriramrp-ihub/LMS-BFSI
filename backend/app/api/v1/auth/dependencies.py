"""Dependency wiring for auth endpoints."""

from __future__ import annotations

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.adapters.email import RecordingEmailAdapter
from app.adapters.redis import InMemoryAuthStore, RedisAuthStore
from app.core.config import AppSettings, get_settings
from app.db.postgres.session import create_postgres_session_factory
from app.db.redis.client import create_redis_client
from app.repositories.auth import AuthRepository
from app.services.auth import (
    AuthPrincipal,
    AuthService,
    AuditService,
    AttemptService,
    EmailVerificationService,
    PasswordResetService,
    PermissionService,
    SessionContext,
    SessionService,
    TokenService,
)


bearer_scheme = HTTPBearer(auto_error=False)
email_adapter = RecordingEmailAdapter()


def get_db_session(settings: AppSettings = Depends(get_settings)):
    session_factory = create_postgres_session_factory(settings)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_auth_store(settings: AppSettings = Depends(get_settings)):
    try:
        return RedisAuthStore(create_redis_client(settings))
    except Exception:
        return InMemoryAuthStore()


def get_auth_service(db: Session = Depends(get_db_session), settings: AppSettings = Depends(get_settings), store=Depends(get_auth_store)) -> AuthService:
    repository = AuthRepository(db)
    token_service = TokenService(settings)
    audit_service = AuditService(repository)
    attempt_service = AttemptService(store, settings)
    session_service = SessionService(repository, store, settings)
    permission_service = PermissionService(repository)
    email_verification_service = EmailVerificationService(repository, email_adapter, audit_service, attempt_service)
    password_reset_service = PasswordResetService(repository, email_adapter, audit_service, attempt_service, settings.auth_password_min_length)
    return AuthService(
        repository=repository,
        token_service=token_service,
        session_service=session_service,
        attempt_service=attempt_service,
        audit_service=audit_service,
        email_verification_service=email_verification_service,
        password_reset_service=password_reset_service,
        permission_service=permission_service,
        settings=settings,
    )


def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthPrincipal:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")
    try:
        return auth_service.authenticate_access_token(credentials.credentials)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


def get_request_context(
    x_forwarded_for: str | None = Header(default=None),
    user_agent: str | None = Header(default=None),
    x_device_label: str | None = Header(default=None),
    x_device_hash: str | None = Header(default=None),
) -> SessionContext:
    return SessionContext(
        device_label=x_device_label,
        device_hash=x_device_hash,
        ip=x_forwarded_for,
        user_agent=user_agent,
    )
