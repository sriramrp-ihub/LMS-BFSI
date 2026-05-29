"""Redis connection factory for cache and queue primitives."""

from redis import Redis

from app.core.config import AppSettings


def create_redis_client(settings: AppSettings) -> Redis:
    return Redis.from_url(settings.redis_url, decode_responses=True)
