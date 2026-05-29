"""RSA key helpers for access-token signing."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.config import AppSettings


@dataclass(slots=True)
class RSAKeyPair:
    private_key_pem: str
    public_key_pem: str


@lru_cache(maxsize=1)
def load_rsa_key_pair(private_key_pem: str | None = None, public_key_pem: str | None = None) -> RSAKeyPair:
    if private_key_pem and public_key_pem:
        return RSAKeyPair(private_key_pem=private_key_pem, public_key_pem=public_key_pem)

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_key_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_key_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return RSAKeyPair(private_key_pem=private_key_bytes.decode("utf-8"), public_key_pem=public_key_bytes.decode("utf-8"))


def load_rsa_key_pair_from_settings(settings: AppSettings) -> RSAKeyPair:
    return load_rsa_key_pair(settings.auth_private_key_pem, settings.auth_public_key_pem)
