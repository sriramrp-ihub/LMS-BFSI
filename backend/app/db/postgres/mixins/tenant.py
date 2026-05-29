"""Future tenant isolation mixin placeholder."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(slots=True)
class FutureTenantMixin:
    tenant_id: UUID | None = None
