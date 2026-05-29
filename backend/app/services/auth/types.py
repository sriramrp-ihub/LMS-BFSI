"""Shared auth service types."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class AuthPrincipal:
    user_id: str
    role: str
    session_id: str
    token_version: int
    email: str


@dataclass(slots=True)
class LoginContext:
    ip: str | None = None
    user_agent: str | None = None
    device_label: str | None = None
    device_hash: str | None = None
