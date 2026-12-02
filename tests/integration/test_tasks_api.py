"""Integration: real HTTP app + real PostgreSQL (Testcontainers, needs Docker)."""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from testcontainers.community.postgres import PostgresContainer

from app.config import Settings
from app.main import create_app

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer("postgres:17-alpine", driver="asyncpg") as pg:
        url = pg.get_connection_url()
        cfg = Config(str(ROOT / "alembic.ini"))
        cfg.attributes["database_url"] = url
        command.upgrade(cfg, "head")  # the real migrations, not create_all()
        yield url


@pytest.fixture(scope="session")
async def client(database_url: str) -> AsyncIterator[AsyncClient]:
    app = create_app(Settings(database_url=database_url, log_level="warning"))
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http,
    ):
        yield http


async def test_full_crud_lifecycle(client: AsyncClient) -> None:
    created = await client.post("/api/v1/tasks", json={"title": "Integration"})
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "pending" and "createdAt" in body
    task_id = body["id"]

    assert (await client.get(f"/api/v1/tasks/{task_id}")).status_code == 200

    updated = await client.patch(f"/api/v1/tasks/{task_id}", json={"status": "done"})
    assert updated.json()["status"] == "done"

    page = (await client.get("/api/v1/tasks", params={"limit": 10})).json()
    assert page["total"] == 1 and page["items"][0]["id"] == task_id

    assert (await client.delete(f"/api/v1/tasks/{task_id}")).status_code == 204
    assert (await client.get(f"/api/v1/tasks/{task_id}")).status_code == 404


@pytest.mark.parametrize(
    ("method", "url", "payload"),
    [
        ("POST", "/api/v1/tasks", {"title": ""}),
        ("POST", "/api/v1/tasks", {"title": "x", "extra": True}),
        ("PATCH", "/api/v1/tasks/not-a-uuid", {}),
        ("GET", "/api/v1/tasks?limit=1000", None),
    ],
)
async def test_invalid_input_returns_400(
    client: AsyncClient, method: str, url: str, payload: dict[str, object] | None
) -> None:
    response = await client.request(method, url, json=payload)
    assert response.status_code == 400


async def test_whitespace_title_is_a_domain_error_422(client: AsyncClient) -> None:
    assert (await client.post("/api/v1/tasks", json={"title": "   "})).status_code == 422


async def test_errors_are_problem_details_with_request_id(client: AsyncClient) -> None:
    missing = "00000000-0000-4000-8000-000000000000"
    res = await client.get(f"/api/v1/tasks/{missing}", headers={"X-Request-Id": "req-123"})
    assert res.status_code == 404
    assert res.headers["content-type"].startswith("application/problem+json")
    assert res.headers["x-request-id"] == "req-123"
    assert res.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": f"Task {missing} not found",
        "instance": f"/api/v1/tasks/{missing}",
        "requestId": "req-123",
    }

    invalid = await client.post("/api/v1/tasks", json={"title": ""})
    assert invalid.status_code == 400
    assert any(e.startswith("title:") for e in invalid.json()["errors"])
    assert invalid.headers["x-request-id"]  # generated when not sent


async def test_health_and_openapi(client: AsyncClient) -> None:
    assert (await client.get("/api/health")).json() == {"status": "ok", "db": "up"}
    spec = (await client.get("/openapi.json")).json()
    assert "/api/v1/tasks" in spec["paths"]
