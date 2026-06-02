"""Auth API routes."""

from __future__ import annotations

from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi import Request

from app.api.v1.auth.dependencies import get_auth_service, get_current_principal, get_request_context
from app.core.config import AppSettings, get_settings
from app.schemas.auth import (
    AdminInstructorDecisionRequest,
    AuthResponse,
    ListSessionsResponse,
    LoginRequest,
    MeResponse,
    RegisterInstructorRequest,
    RegisterLearnerRequest,
    RequestResetRequest,
    ResetPasswordRequest,
    ResendVerificationRequest,
    UserRead,
    VerifyEmailRequest,
)


auth_router = APIRouter(prefix="/auth", tags=["auth"])
admin_router = APIRouter(prefix="/admin", tags=["admin-auth"])


def _set_refresh_cookie(response: Response, refresh_token: str, settings: AppSettings, max_age_seconds: int) -> None:
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
        max_age=max_age_seconds,
        path="/",
    )


def _clear_refresh_cookie(response: Response, settings: AppSettings) -> None:
    response.delete_cookie(settings.auth_cookie_name, path="/")


def _validate_browser_origin(request: Request, settings: AppSettings) -> None:
    origin = request.headers.get("origin")
    if origin is None:
        referer = request.headers.get("referer")
        if referer:
            parsed = urlparse(referer)
            if parsed.scheme and parsed.netloc:
                origin = f"{parsed.scheme}://{parsed.netloc}"

    if origin is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="browser origin required")

    allowed_origin = settings.frontend_origin.rstrip("/")
    if origin.rstrip("/") != allowed_origin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="invalid browser origin")


@auth_router.post("/register/learner", response_model=AuthResponse)
def register_learner(payload: RegisterLearnerRequest, auth_service=Depends(get_auth_service)) -> AuthResponse:
    try:
        return auth_service.register_learner(email=payload.email, password=payload.password)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/register/instructor", response_model=AuthResponse)
def register_instructor(payload: RegisterInstructorRequest, auth_service=Depends(get_auth_service)) -> AuthResponse:
    try:
        return auth_service.register_instructor(email=payload.email, password=payload.password)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, auth_service=Depends(get_auth_service), context=Depends(get_request_context), settings: AppSettings = Depends(get_settings)) -> AuthResponse:
    try:
        result = auth_service.login(email=payload.email, password=payload.password, context=context)
        if result.tokens is not None:
            _set_refresh_cookie(response, result.tokens.refresh_token, settings, result.tokens.refresh_expires_in)
        return result
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/refresh", response_model=AuthResponse)
def refresh(request: Request, response: Response, auth_service=Depends(get_auth_service), settings: AppSettings = Depends(get_settings)) -> AuthResponse:
    _validate_browser_origin(request, settings)
    refresh_token = request.cookies.get(settings.auth_cookie_name)
    if refresh_token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="refresh cookie required")
    try:
        result = auth_service.refresh(refresh_token=refresh_token)
        if result.tokens is not None:
            _set_refresh_cookie(response, result.tokens.refresh_token, settings, result.tokens.refresh_expires_in)
        return result
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal), settings: AppSettings = Depends(get_settings)) -> Response:
    _validate_browser_origin(request, settings)
    auth_service.logout(principal=principal)
    _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@auth_router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all(request: Request, response: Response, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal), settings: AppSettings = Depends(get_settings)) -> Response:
    _validate_browser_origin(request, settings)
    auth_service.logout_all(principal=principal)
    _clear_refresh_cookie(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@auth_router.post("/verify-email", response_model=AuthResponse)
def verify_email(payload: VerifyEmailRequest, auth_service=Depends(get_auth_service)) -> AuthResponse:
    try:
        user = auth_service.verify_email(payload.token)
        return AuthResponse(user=user, verification_required=False)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/resend-verification", response_model=AuthResponse)
def resend_verification(payload: ResendVerificationRequest, auth_service=Depends(get_auth_service)) -> AuthResponse:
    try:
        auth_service.resend_verification(str(payload.email))
        user = auth_service.repository.get_user_by_email(str(payload.email))
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")
        return AuthResponse(user=UserRead.model_validate(user, from_attributes=True), verification_required=True)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.post("/request-reset", response_model=AuthResponse)
def request_reset(payload: RequestResetRequest, auth_service=Depends(get_auth_service)) -> AuthResponse:
    auth_service.request_password_reset(str(payload.email))
    user = auth_service.repository.get_user_by_email(str(payload.email))
    if user is None:
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        return AuthResponse(user=UserRead(id="00000000-0000-0000-0000-000000000000", email=payload.email, role="LEARNER", status="EMAIL_UNVERIFIED", token_version=0, email_verified=False, created_at=now, updated_at=now), verification_required=True)
    return AuthResponse(user=UserRead.model_validate(user, from_attributes=True), verification_required=True)


@auth_router.post("/reset-password", response_model=AuthResponse)
def reset_password(payload: ResetPasswordRequest, auth_service=Depends(get_auth_service)) -> AuthResponse:
    try:
        user = auth_service.reset_password(payload.token, payload.new_password)
        return AuthResponse(user=user, verification_required=False)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@auth_router.get("/me", response_model=MeResponse)
def me(auth_service=Depends(get_auth_service), principal=Depends(get_current_principal)) -> MeResponse:
    return auth_service.me(principal=principal)


@auth_router.get("/sessions", response_model=ListSessionsResponse)
def sessions(auth_service=Depends(get_auth_service), principal=Depends(get_current_principal)) -> ListSessionsResponse:
    return ListSessionsResponse(sessions=auth_service.list_sessions(principal=principal))


@auth_router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_session(session_id: str, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal)) -> Response:
    auth_service.revoke_session(principal=principal, session_id=session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_router.post("/instructor/{instructor_id}/approve", response_model=UserRead)
def approve_instructor(instructor_id: str, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal), payload: AdminInstructorDecisionRequest | None = None) -> UserRead:
    if not auth_service.permission_service.is_admin(principal.role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin access required")
    try:
        return auth_service.approve_instructor(instructor_id=instructor_id, approved_by=principal.user_id)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@admin_router.post("/instructor/{instructor_id}/reject", response_model=UserRead)
def reject_instructor(instructor_id: str, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal), payload: AdminInstructorDecisionRequest | None = None) -> UserRead:
    if not auth_service.permission_service.is_admin(principal.role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin access required")
    try:
        return auth_service.reject_instructor(instructor_id=instructor_id, rejected_by=principal.user_id, reason=payload.reason if payload else None)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@admin_router.post("/instructor/{instructor_id}/suspend", response_model=UserRead)
def suspend_instructor(instructor_id: str, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal), payload: AdminInstructorDecisionRequest | None = None) -> UserRead:
    if not auth_service.permission_service.is_admin(principal.role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin access required")
    try:
        return auth_service.suspend_instructor(instructor_id=instructor_id, suspended_by=principal.user_id, reason=payload.reason if payload else None)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@admin_router.post("/users/{user_id}/revoke-access", response_model=UserRead)
def revoke_access(user_id: str, auth_service=Depends(get_auth_service), principal=Depends(get_current_principal), payload: AdminInstructorDecisionRequest | None = None) -> UserRead:
    if not auth_service.permission_service.is_admin(principal.role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="admin access required")
    try:
        return auth_service.revoke_access(user_id=user_id, revoked_by=principal.user_id, reason=payload.reason if payload else None)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
