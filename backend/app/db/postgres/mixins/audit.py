"""Audit mixin placeholder."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(slots=True)
class AuditMixin:
    created_by: UUID | None = None
    updated_by: UUID | None = None
