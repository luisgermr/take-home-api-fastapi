"""Single error boundary: every error leaves the API as RFC 9457 application/problem+json."""

from http import HTTPStatus
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.domain.task import InvalidTaskError, TaskNotFoundError

log = structlog.get_logger()


def problem(
    request: Request, status: int, detail: str, errors: list[str] | None = None
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "requestId": getattr(request.state, "request_id", None),
    }
    if errors is not None:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, media_type="application/problem+json")


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def on_validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # 400 (FastAPI's default is 422) keeps one contract: 400 input, 422 domain rule.
        errors = [
            f"{'.'.join(str(p) for p in e['loc'] if p != 'body')}: {e['msg']}" for e in exc.errors()
        ]
        return problem(request, 400, "Invalid request", errors)

    @app.exception_handler(HTTPException)
    async def on_http(request: Request, exc: HTTPException) -> JSONResponse:
        return problem(request, exc.status_code, str(exc.detail))

    @app.exception_handler(TaskNotFoundError)
    async def on_not_found(request: Request, exc: TaskNotFoundError) -> JSONResponse:
        return problem(request, 404, str(exc))

    @app.exception_handler(InvalidTaskError)
    async def on_invalid(request: Request, exc: InvalidTaskError) -> JSONResponse:
        return problem(request, 422, str(exc))

    @app.exception_handler(Exception)
    async def on_unexpected(request: Request, exc: Exception) -> JSONResponse:
        # Never leak internals to the client; keep the details in the logs.
        log.exception("unhandled_error")
        return problem(request, 500, "Unexpected error")
