"""Declarative base and model foundation for future PostgreSQL models."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase

from .mixins import (
    AuditMixin,
    FutureTenantMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKey,
    VersionMixin,
)


class Base(DeclarativeBase):
    pass


class BaseModel(Base):
    __abstract__ = True


__all__ = [
    "AuditMixin",
    "Base",
    "BaseModel",
    "FutureTenantMixin",
    "SoftDeleteMixin",
    "TimestampMixin",
    "UUIDPrimaryKey",
    "VersionMixin",
]

