"""Config loader that supports environment switching for the scaffold."""

import os
from pathlib import Path

from .settings import AppSettings, _cached_settings


def _environment_file(environment: str | None = None) -> str | None:
    selected_environment = environment or os.getenv("APP_ENV", "dev")
    base_path = Path(__file__).resolve().parents[4] / "env"
    candidate = base_path / f".env.{selected_environment}"
    return str(candidate) if candidate.exists() else None


def load_settings(environment: str | None = None) -> AppSettings:
    return _cached_settings(_environment_file(environment))


def get_settings() -> AppSettings:
    return load_settings()

