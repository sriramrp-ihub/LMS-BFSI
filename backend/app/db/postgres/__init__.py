"""PostgreSQL infrastructure bootstrap."""

from app.core.config import AppSettings

from .base import Base
from .connection import create_postgres_engine
from .session import create_postgres_session_factory


def bootstrap_postgres(settings: AppSettings) -> dict[str, str]:
    engine = create_postgres_engine(settings)
    create_postgres_session_factory(settings)

    from app.models import auth as _auth_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    return {"service": "postgres", "status": "configured"}
