# api-fastapi

FastAPI + SQLAlchemy 2 (async) + Alembic + PostgreSQL, managed with [uv](https://docs.astral.sh/uv/).
Architecture, contract and conventions: see the [root README](../README.md).

```bash
cp .env.example .env && uv sync
uv run alembic upgrade head
uv run uvicorn app.main:create_app --factory --reload   # http://localhost:8000/docs
uv run pytest                     # unit + integration (Docker)
uv run pytest -m "not integration"
uv run pytest --cov
uv run ruff format --check . && uv run ruff check . && uv run mypy src tests
uv run alembic revision --autogenerate -m "add something"
```
