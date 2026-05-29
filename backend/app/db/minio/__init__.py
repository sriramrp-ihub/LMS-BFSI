"""MinIO infrastructure bootstrap."""

from app.core.config import AppSettings

from .client import create_minio_client


BUCKETS = (
    "documents",
    "course_assets",
    "certificates",
    "exports",
    "generated_content",
    "media",
)


def bootstrap_minio(settings: AppSettings) -> dict[str, str]:
    create_minio_client(settings)
    return {"service": "minio", "status": "configured"}
