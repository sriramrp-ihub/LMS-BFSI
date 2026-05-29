"""Engine manager placeholder for sync and async SQLAlchemy engines."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class EngineManager:
    sync_engine: object | None = None
    async_engine: object | None = None
