"""SQLAlchemy engine wiring for PostgreSQL."""

from sqlalchemy import create_engine

from app.core.config import AppSettings


def create_postgres_engine(settings: AppSettings):
    return create_engine(settings.database_url, pool_pre_ping=True, future=True)
