"""Connection manager placeholder for sync and async DB wiring."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ConnectionSettings:
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    pool_recycle: int = 1800
    connect_timeout: int = 10
    retry_attempts: int = 3


def build_connection_settings() -> ConnectionSettings:
    return ConnectionSettings()
