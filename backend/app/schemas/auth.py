"""Pydantic schemas for the auth API."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class RegisterLearnerRequest(BaseModel):
    email: EmailStr
    password: str
    device_label: str | None = None
    device_hash: str | None = None
    ip: str | None = None
    user_agent: str | None = None


class RegisterInstructorRequest(RegisterLearnerRequest):
    pass


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    device_label: str | None = None
    device_hash: str | None = None
    ip: str | None = None
    user_agent: str | None = None


class RefreshRequest(BaseModel):
    refresh_token: str | None = None
    session_id: UUID | None = None


class LogoutRequest(BaseModel):
    refresh_token: str | None = None
    session_id: UUID | None = None


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class RequestResetRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class SessionRead(BaseModel):
    session_id: UUID
    user_id: UUID
    device_label: str | None = None
    device_hash: str
    ip: str | None = None
    last_active: datetime
    status: str
    created_at: datetime
    revoked_at: datetime | None = None


class PermissionRead(BaseModel):
    id: UUID
    name: str
    description: str | None = None


class UserRead(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    status: str
    token_version: int
    email_verified: bool
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    created_by: UUID | None = None
    updated_by: UUID | None = None


class AuthTokens(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = Field(default="Bearer")
    expires_in: int
    refresh_expires_in: int
    session_id: UUID


class AuthResponse(BaseModel):
    user: UserRead
    tokens: AuthTokens | None = None
    verification_required: bool = False


class MeResponse(BaseModel):
    user: UserRead
    sessions: list[SessionRead] = Field(default_factory=list)


class ListSessionsResponse(BaseModel):
    sessions: list[SessionRead]


class AdminInstructorDecisionRequest(BaseModel):
    reason: str | None = None


class AuditLogRead(BaseModel):
    event_id: UUID
    user_id: UUID | None = None
    session_id: UUID | None = None
    event_type: str
    outcome: str
    ip: str | None = None
    user_agent: str | None = None
    metadata: dict[str, object] | None = None
    created_at: datetime
