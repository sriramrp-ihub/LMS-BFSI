"""Database infrastructure bootstrap for the INFRA v1 scaffold."""

from app.core.config import AppSettings


def bootstrap_infrastructure(settings: AppSettings) -> dict[str, object]:
    from .minio import bootstrap_minio
    from .postgres import Base, bootstrap_postgres
    from .qdrant import bootstrap_qdrant
    from .redis import bootstrap_redis

    return {
        "postgres": bootstrap_postgres(settings),
        "redis": bootstrap_redis(settings),
        "qdrant": bootstrap_qdrant(settings),
        "minio": bootstrap_minio(settings),
        "base": Base,
    }

