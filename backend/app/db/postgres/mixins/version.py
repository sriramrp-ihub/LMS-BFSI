"""Versioning mixin placeholder."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class VersionMixin:
    version: int = 1
