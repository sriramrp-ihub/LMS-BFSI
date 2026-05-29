"""Shared auth test helpers."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.adapters.email.provider import RecordingEmailAdapter
from app.adapters.redis.auth_store import InMemoryAuthStore
from app.api.v1.auth.dependencies import get_auth_service, get_settings
from app.core.config import AppSettings
from app.core.security import hash_password
from app.db.postgres.base import Base
from app.domain.auth.enums import InstructorStatus, Role
from app.models import auth as _auth_models  # noqa: F401
from app.models.auth import User
from app.repositories.auth import AuthRepository
from app.services.auth import (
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

TEST_PASSWORD = "StrongPass1!"
TEST_EMAIL = "learner@example.com"
TEST_INSTRUCTOR_EMAIL = "instructor@example.com"
TEST_ADMIN_EMAIL = "admin@example.com"


@dataclass(slots=True)
class AuthTestStack:
    settings: AppSettings
    engine: object
    session: Session
    store: InMemoryAuthStore
    email_adapter: RecordingEmailAdapter
    repository: AuthRepository
    token_service: TokenService
    session_service: SessionService
    attempt_service: AttemptService
    audit_service: AuditService
    email_verification_service: EmailVerificationService
    password_reset_service: PasswordResetService
    permission_service: PermissionService
    auth_service: AuthService


def build_settings() -> AppSettings:
    return AppSettings(
        app_name="Test BFSI LMS",
        app_env="dev",
        database_url="sqlite+pysqlite://",
        auth_cookie_secure=False,
        auth_password_min_length=12,
        auth_login_ip_limit=5,
        auth_login_ip_window_minutes=15,
        auth_login_user_limit=10,
        auth_login_user_window_minutes=60,
        auth_password_reset_limit=3,
        auth_password_reset_window_minutes=60,
        auth_refresh_limit=30,
        auth_refresh_window_minutes=1,
    )


def build_stack() -> AuthTestStack:
    settings = build_settings()
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    db_session = session_factory()
    store = InMemoryAuthStore()
    email_adapter = RecordingEmailAdapter()
    repository = AuthRepository(db_session)
    token_service = TokenService(settings)
    attempt_service = AttemptService(store, settings)
    audit_service = AuditService(repository)
    session_service = SessionService(repository, store, settings)
    permission_service = PermissionService(repository)
    email_verification_service = EmailVerificationService(repository, email_adapter, audit_service, attempt_service)
    password_reset_service = PasswordResetService(repository, email_adapter, audit_service, attempt_service, settings.auth_password_min_length)
    auth_service = AuthService(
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
    return AuthTestStack(
        settings=settings,
        engine=engine,
        session=db_session,
        store=store,
        email_adapter=email_adapter,
        repository=repository,
        token_service=token_service,
        session_service=session_service,
        attempt_service=attempt_service,
        audit_service=audit_service,
        email_verification_service=email_verification_service,
        password_reset_service=password_reset_service,
        permission_service=permission_service,
        auth_service=auth_service,
    )


@contextmanager
def auth_client(stack: AuthTestStack) -> Iterator[TestClient]:
    import app.main as app_module

    original_bootstrap_infrastructure = app_module.bootstrap_infrastructure
    original_bootstrap_workers = app_module.bootstrap_workers
    app_module.bootstrap_infrastructure = lambda settings: {}
    app_module.bootstrap_workers = lambda settings: {}
    app_module.app.dependency_overrides[get_auth_service] = lambda: stack.auth_service
    app_module.app.dependency_overrides[get_settings] = lambda: stack.settings
    client = TestClient(app_module.app)
    try:
        yield client
    finally:
        client.close()
        app_module.app.dependency_overrides.clear()
        app_module.bootstrap_infrastructure = original_bootstrap_infrastructure
        app_module.bootstrap_workers = original_bootstrap_workers


def extract_token(email_adapter: RecordingEmailAdapter, prefix: str) -> str:
    for message in reversed(email_adapter.messages):
        if prefix in message.body:
            return message.body.split(prefix, 1)[1].strip()
    raise AssertionError(f"token with prefix {prefix!r} not found")


def create_admin_user(stack: AuthTestStack, email: str = TEST_ADMIN_EMAIL) -> User:
    return stack.repository.create_user(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        role=Role.ADMIN.value,
        status=InstructorStatus.APPROVED.value,
        token_version=1,
        email_verified=True,
    )


def session_context(ip: str = "203.0.113.10", user_agent: str = "pytest-client", device_label: str = "laptop", device_hash: str = "device-hash") -> SessionContext:
    return SessionContext(ip=ip, user_agent=user_agent, device_label=device_label, device_hash=device_hash)
