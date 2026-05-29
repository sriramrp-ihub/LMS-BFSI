"""Soft delete mixin placeholder."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class SoftDeleteMixin:
    deleted_at: datetime | None = None
    is_deleted: bool = False
