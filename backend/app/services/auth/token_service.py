"""Access and refresh token service."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.config import AppSettings
from app.core.security import AccessTokenClaims, create_access_token_claims, decode_access_token, encode_access_token, generate_opaque_token, hash_token, load_rsa_key_pair_from_settings
from app.domain.auth.enums import Role


@dataclass(slots=True)
class TokenService:
    settings: AppSettings
    key_pair: object = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self.key_pair = load_rsa_key_pair_from_settings(self.settings)

    def issue_access_token(self, *, user_id: str, role: str, session_id: str, token_version: int) -> tuple[str, AccessTokenClaims]:
        claims = create_access_token_claims(
            user_id=user_id,
            role=role,
            session_id=session_id,
            token_version=token_version,
            ttl_minutes=self.settings.auth_access_token_ttl_minutes,
        )
        return encode_access_token(claims, self.key_pair), claims

    def decode_access_token(self, token: str) -> dict[str, object]:
        return decode_access_token(token, self.key_pair)

    def issue_refresh_token(self) -> tuple[str, str]:
        token = generate_opaque_token()
        return token, hash_token(token)

    def access_ttl_seconds(self) -> int:
        return self.settings.auth_access_token_ttl_minutes * 60

    def refresh_ttl_seconds_for_role(self, role: str) -> int:
        if role == Role.ADMIN.value:
            return self.settings.auth_refresh_ttl_admin_hours * 3600
        if role == Role.INSTRUCTOR.value:
            return self.settings.auth_refresh_ttl_instructor_days * 86400
        return self.settings.auth_refresh_ttl_learner_days * 86400
