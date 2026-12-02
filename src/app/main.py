"""App factory: composition root (config, DB, routers, error mapping)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings
from app.domain.task import InvalidTaskError, TaskNotFoundError
from app.infrastructure.db import Database
from app.presentation.routes import health, tasks


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()  # read from env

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
    )
    app.include_router(tasks)
    app.include_router(health)

    # Same error contract as the NestJS template: 400 invalid input, 404 missing, 422 domain rule.
    def error(code: int, message: object) -> JSONResponse:
        return JSONResponse(status_code=code, content={"statusCode": code, "message": message})

    @app.exception_handler(RequestValidationError)
    async def on_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        return error(status.HTTP_400_BAD_REQUEST, [e["msg"] for e in exc.errors()])

    @app.exception_handler(TaskNotFoundError)
    async def on_not_found(_: Request, exc: TaskNotFoundError) -> JSONResponse:
        return error(status.HTTP_404_NOT_FOUND, str(exc))

    @app.exception_handler(InvalidTaskError)
    async def on_invalid(_: Request, exc: InvalidTaskError) -> JSONResponse:
        return error(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))

    return app
