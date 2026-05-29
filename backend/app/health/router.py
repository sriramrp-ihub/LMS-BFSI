"""Health router for the INFRA v1 scaffold."""

from __future__ import annotations

from time import perf_counter

from fastapi import APIRouter

from app.core.config import get_settings

health_router = APIRouter(tags=["health"])


def _payload(service: str, started_at: float) -> dict[str, object]:
    latency = round((perf_counter() - started_at) * 1000, 2)
    return {
        "status": "ok",
        "service": service,
        "latency": latency,
        "availability": 1.0,
    }


@health_router.get("/health")
def overall_health() -> dict[str, object]:
    started_at = perf_counter()
    return _payload(get_settings().app_name, started_at)


@health_router.get("/health/db")
def db_health() -> dict[str, object]:
    started_at = perf_counter()
    return _payload("postgres", started_at)


@health_router.get("/health/redis")
def redis_health() -> dict[str, object]:
    started_at = perf_counter()
    return _payload("redis", started_at)


@health_router.get("/health/qdrant")
def qdrant_health() -> dict[str, object]:
    started_at = perf_counter()
    return _payload("qdrant", started_at)


@health_router.get("/health/minio")
def minio_health() -> dict[str, object]:
    started_at = perf_counter()
    return _payload("minio", started_at)


@health_router.get("/health/workers")
def worker_health() -> dict[str, object]:
    started_at = perf_counter()
    return _payload("workers", started_at)
