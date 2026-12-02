"""App factory: composition root (config, logging, DB, routers, error mapping)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.infrastructure.db import Database
from app.logging import configure_logging, install_request_context
from app.presentation.errors import install_error_handlers
from app.presentation.routes import health, tasks


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()  # read from env
    configure_logging(settings.log_level, settings.log_format)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.db = Database(settings.database_url)
        yield
        await app.state.db.dispose()

    app = FastAPI(
        title="Take-home API",
        description="FastAPI + SQLAlchemy + PostgreSQL",
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.cors_origin],
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id"],
    )
    install_request_context(app)
    install_error_handlers(app)
    app.include_router(tasks)
    app.include_router(health)
    return app
