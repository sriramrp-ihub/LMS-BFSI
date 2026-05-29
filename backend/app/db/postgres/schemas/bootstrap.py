"""Schema bootstrap helpers for the DB strategy layer."""

from __future__ import annotations

from .manager import SchemaManager, bootstrap_schemas


def build_schema_bootstrap() -> SchemaManager:
    return bootstrap_schemas()
