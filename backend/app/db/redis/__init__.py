"""Redis infrastructure bootstrap."""

from app.core.config import AppSettings

from .client import create_redis_client


def bootstrap_redis(settings: AppSettings) -> dict[str, str]:
    create_redis_client(settings)
    return {"service": "redis", "status": "configured"}
