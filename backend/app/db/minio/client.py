"""MinIO client factory for object storage."""

from minio import Minio

from app.core.config import AppSettings


def create_minio_client(settings: AppSettings) -> Minio:
    endpoint = settings.minio_endpoint.replace("http://", "").replace("https://", "")
    secure = settings.minio_endpoint.startswith("https://")
    return Minio(
        endpoint=endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=secure,
    )
