"""SQLAlchemy session wiring for PostgreSQL."""

from sqlalchemy.orm import sessionmaker

from app.core.config import AppSettings

from .connection import create_postgres_engine


def create_postgres_session_factory(settings: AppSettings):
    engine = create_postgres_engine(settings)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
