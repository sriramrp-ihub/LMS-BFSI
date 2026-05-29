"""Password hashing and policy helpers for auth."""

from __future__ import annotations

import re

import bcrypt


_PASSWORD_POLICY = {
    "min_length": 12,
    "upper": re.compile(r"[A-Z]"),
    "lower": re.compile(r"[a-z]"),
    "digit": re.compile(r"[0-9]"),
    "symbol": re.compile(r"[^A-Za-z0-9]"),
}


def validate_password_policy(password: str, min_length: int = 12) -> None:
    if len(password) < min_length:
        raise ValueError("password must be at least %s characters long" % min_length)
    if not _PASSWORD_POLICY["upper"].search(password):
        raise ValueError("password must include an uppercase character")
    if not _PASSWORD_POLICY["lower"].search(password):
        raise ValueError("password must include a lowercase character")
    if not _PASSWORD_POLICY["digit"].search(password):
        raise ValueError("password must include a digit")
    if not _PASSWORD_POLICY["symbol"].search(password):
        raise ValueError("password must include a symbol")


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
