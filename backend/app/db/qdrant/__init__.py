"""Qdrant infrastructure bootstrap."""

from app.core.config import AppSettings

from .client import create_qdrant_client


def bootstrap_qdrant(settings: AppSettings) -> dict[str, str]:
    create_qdrant_client(settings)
    return {"service": "qdrant", "status": "configured"}
