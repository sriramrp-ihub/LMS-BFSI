"""FastAPI application entrypoint for the INFRA v1 scaffold."""

from fastapi import FastAPI

from app.api.v1.auth import admin_router, auth_router
from app.core.config import get_settings
from app.db import bootstrap_infrastructure
from app.health import health_router
from app.workers import bootstrap_workers


def create_app() -> FastAPI:
	settings = get_settings()
	app = FastAPI(title=settings.app_name, version="0.1.0")

	app.include_router(health_router)
	app.include_router(auth_router)
	app.include_router(admin_router)

	@app.on_event("startup")
	async def _startup() -> None:
		bootstrap_infrastructure(settings)
		bootstrap_workers(settings)

	return app


app = create_app()



