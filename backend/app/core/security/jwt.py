"""RS256 access-token helpers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import secrets
from uuid import UUID

import jwt

from app.core.security.keys import RSAKeyPair


@dataclass(slots=True)
class AccessTokenClaims:
    user_id: str
    role: str
    session_id: str
    token_version: int
    iat: int
    exp: int
    jti: str


def create_access_token_claims(
    *,
    user_id: UUID | str,
    role: str,
    session_id: UUID | str,
    token_version: int,
    ttl_minutes: int,
) -> AccessTokenClaims:
    issued_at = datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=ttl_minutes)
    return AccessTokenClaims(
        user_id=str(user_id),
        role=role,
        session_id=str(session_id),
        token_version=token_version,
        iat=int(issued_at.timestamp()),
        exp=int(expires_at.timestamp()),
        jti=secrets.token_hex(16),
    )


def encode_access_token(claims: AccessTokenClaims, key_pair: RSAKeyPair) -> str:
    payload = asdict(claims)
    return jwt.encode(payload, key_pair.private_key_pem, algorithm="RS256")


def decode_access_token(token: str, key_pair: RSAKeyPair) -> dict[str, object]:
    return jwt.decode(token, key_pair.public_key_pem, algorithms=["RS256"])
