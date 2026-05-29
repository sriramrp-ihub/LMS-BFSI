"""Seed registry and environment mapping helpers."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class SeedEnvironmentMapping:
    mapping: dict[str, str] = field(default_factory=dict)


def create_seed_registry() -> dict[str, object]:
    return {"status": "pending"}
