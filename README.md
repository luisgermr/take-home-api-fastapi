# Take-home API · FastAPI

[![CI](https://github.com/luisgermr/take-home-api-fastapi/actions/workflows/ci.yml/badge.svg)](https://github.com/luisgermr/take-home-api-fastapi/actions/workflows/ci.yml)
[![Coverage Status](https://coveralls.io/repos/github/luisgermr/take-home-api-fastapi/badge.svg?branch=main)](https://coveralls.io/github/luisgermr/take-home-api-fastapi?branch=main)
[![Release](https://img.shields.io/github/v/release/luisgermr/take-home-api-fastapi?sort=semver)](https://github.com/luisgermr/take-home-api-fastapi/releases)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-fe5196?logo=conventionalcommits&logoColor=white)](https://www.conventionalcommits.org)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2-D71F00?logo=sqlalchemy&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)
![uv](https://img.shields.io/badge/uv-managed-DE5FE9?logo=uv&logoColor=white)

Production-minded REST API template for take-home challenges (and the base for AI-engineering
services): FastAPI, SQLAlchemy 2 (async), Alembic and PostgreSQL, managed with
[uv](https://docs.astral.sh/uv/). One example resource (`tasks`) runs through every layer.

Companion repos with the same HTTP contract:
[take-home-api-nest](https://github.com/luisgermr/take-home-api-nest) (NestJS) and
[take-home-web](https://github.com/luisgermr/take-home-web) (Angular front).

## Quick start

```bash
cp .env.example .env
docker compose up -d db           # PostgreSQL only
uv sync
uv run alembic upgrade head
uv run python -m app.seed          # optional demo data
uv run uvicorn app.main:create_app --factory --reload   # http://localhost:8000/docs
```

Everything in Docker: `docker compose up --build` (API on :8000, migrations applied on start).
Wipe the DB: `docker compose down -v`.

## Database: migrations and seeds

| Task               | Command                                                            |
| ------------------ | ------------------------------------------------------------------ |
| Apply migrations   | `uv run alembic upgrade head` (the container runs it on start)     |
| Create a migration | `uv run alembic revision --autogenerate -m "name"`                 |
| Revert the last one| `uv run alembic downgrade -1`                                      |
| Seed demo data     | `uv run python -m app.seed` (container: `docker compose exec api python -m app.seed`) |

Seeds are idempotent (only an empty table is seeded) and go through the `CreateTask` use case,
so demo rows obey the same domain rules as real ones.

## API

| Method   | Path                              | Result                                                            |
| -------- | --------------------------------- | ----------------------------------------------------------------- |
| `POST`   | `/api/v1/tasks`                   | 201 task · 400 invalid input · 422 domain rule (e.g. blank title) |
| `GET`    | `/api/v1/tasks?limit=20&offset=0` | 200 `{ items, total, limit, offset }`                             |
| `GET`    | `/api/v1/tasks/{id}`              | 200 · 404                                                         |
| `PATCH`  | `/api/v1/tasks/{id}`              | 200 · 400 · 404                                                   |
| `DELETE` | `/api/v1/tasks/{id}`              | 204 · 404                                                         |
| `GET`    | `/api/health`                     | 200 `{ status, db }` (checks the DB)                              |

Swagger UI at `/docs` (OpenAPI JSON at `/openapi.json`). JSON is camelCase (Pydantic alias
generator).

Errors follow [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) (`application/problem+json`):

```json
{
  "type": "about:blank",
  "title": "Not Found",
  "status": 404,
  "detail": "Task 7f… not found",
  "instance": "/api/v1/tasks/7f…",
  "requestId": "3c9e…"
}
```

Validation errors are 400 (FastAPI's default is 422) with `errors: ["field: message", …]`, so the
contract is 400 invalid input, 404 missing, 422 domain rule. Unknown errors return a generic 500
and are logged; internals never reach the client.

**Logging**: structured logs with structlog, one line per request (method, path, status,
duration). Every request gets an id (`X-Request-Id`, taken from the caller or generated) that is
echoed in the response, bound to every log line and included in error bodies. `LOG_FORMAT=json` for
production, `console` for development.

## Architecture

Clean Architecture; dependencies point inwards only.

```
src/app/
├── domain/          task.py (frozen dataclass + rules + errors), ports.py (Protocols)
├── application/     use_cases.py: one class per action, depends only on ports
├── infrastructure/  db.py (engine, session, ORM model), adapters.py (repository, clock, ids)
├── presentation/    schemas.py (contract), routes.py (HTTP → use cases), errors.py (RFC 9457)
├── config.py        pydantic-settings (fail fast; accepts postgres:// URLs)
├── logging.py       structlog setup + request-id middleware
└── main.py          create_app(): composition root and error mapping
migrations/          Alembic (async), reads the same Settings as the app
```

- **Domain** is plain Python (no FastAPI/SQLAlchemy). Immutable `Task`; `update()` returns a new one.
- **Ports** are `typing.Protocol`s: adapters and test fakes satisfy them structurally.
- **Schema** changes only through Alembic migrations; `create_all` is never used.

### SOLID, DRY, YAGNI

| Principle             | Where                                                                    |
| --------------------- | ------------------------------------------------------------------------ |
| Single responsibility | One use case per class; routes only translate HTTP                       |
| Open/closed           | New behaviour = new use case / adapter, existing ones untouched          |
| Liskov                | The in-memory repository in tests replaces the SQL one                   |
| Interface segregation | Small Protocols (`Clock`, `IdGenerator`, `TaskRepository`)               |
| Dependency inversion  | Use cases receive ports; FastAPI dependencies inject the adapters        |
| DRY                   | Alembic and the app share `Settings`; one error helper for all handlers  |
| YAGNI                 | No generic repository, no DI container, no auth or cache until needed    |

## Quality

| Check       | Tool                                                             | Command                          |
| ----------- | ---------------------------------------------------------------- | -------------------------------- |
| Format      | Ruff format                                                      | `uv run ruff format --check .`   |
| Lint        | Ruff (pyflakes, bugbear, isort, pyupgrade, async…)               | `uv run ruff check .`            |
| Types       | mypy `--strict` + Pydantic plugin                                | `uv run mypy src tests`          |
| Unit        | pytest: use cases with in-memory fakes                           | `uv run pytest -m "not integration"` |
| Integration | pytest + httpx + Testcontainers PostgreSQL + real migrations     | `uv run pytest -m integration`   |
| Coverage    | coverage.py (branches), lcov → Coveralls                         | `uv run pytest --cov`            |

## CI/CD and versioning

- **CI** (GitHub Actions, `.github/workflows/ci.yml`): format, lint, types, unit + integration tests
  with coverage uploaded to Coveralls, and a Docker build.
- **Versioning**: [Conventional Commits](https://www.conventionalcommits.org). release-please keeps a
  release PR with CHANGELOG and SemVer bump in `pyproject.toml`; merging it tags `vX.Y.Z`, creates
  the GitHub release and pushes `ghcr.io/luisgermr/take-home-api-fastapi:X.Y.Z`.
- **Deployment**: Docker image (multi-stage with uv, non-root, healthcheck). Target platform: Vercel
  (not configured yet).

## Contributing

- Install the Git hooks once: `uv run pre-commit install`. **pre-commit** runs Ruff (lint + format)
  and hygiene checks (whitespace, YAML/TOML, large files, private keys); **commit-msg** enforces
  [Conventional Commits](https://www.conventionalcommits.org).
- `main` is protected: changes go through a PR with green CI (quality, Docker build and commitlint).
- Dependabot opens weekly grouped updates for uv, GitHub Actions and Docker.

## Configuration

| Variable       | Example                                              | Notes                                |
| -------------- | ---------------------------------------------------- | ------------------------------------ |
| `DATABASE_URL` | `postgresql+asyncpg://app:app@localhost:5432/app`    | Required; `postgres://` also accepted |
| `CORS_ORIGIN`  | `http://localhost:4200`                              |                                      |
| `LOG_LEVEL`    | `info`                                               | `debug`, `warning`…                   |
| `LOG_FORMAT`   | `json`                                               | `console` in development             |
| `APP_VERSION`  | `1.2.0`                                              | Shown in OpenAPI                     |
| `POSTGRES_*`   | `POSTGRES_USER=app`                                  | Used by docker compose               |

`.env.example` is committed; `.env` is git-ignored (`cp .env.example .env`).

## Adding a feature

1. Domain: entity/rules and ports, unit tests first.
2. Application: one use case per action.
3. Infrastructure: ORM model, migration (`uv run alembic revision --autogenerate -m "name"`),
   adapter.
4. Presentation: Pydantic schemas and route.
5. Integration test for the endpoint.
6. Conventional Commit.

## Decisions and trade-offs

- Async SQLAlchemy + asyncpg: I/O-bound workloads (DB, LLM/HTTP calls) don't block the event loop.
- Offset pagination: enough for the example; use cursors for large or fast-changing lists.
- Timestamps come from the domain (injected `Clock`), so rules and tests are deterministic.
- Migrations run on container start: right for one instance; with replicas, run them as a release
  step.
