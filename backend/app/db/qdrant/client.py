"""Qdrant client factory for vector storage."""

from qdrant_client import QdrantClient

from app.core.config import AppSettings


def create_qdrant_client(settings: AppSettings) -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url)
