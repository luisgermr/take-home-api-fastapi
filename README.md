# api-fastapi

[![CI](https://github.com/luisgermr/take-home-templates/actions/workflows/ci.yml/badge.svg)](https://github.com/luisgermr/take-home-templates/actions/workflows/ci.yml)
[![Coverage Status](https://coveralls.io/repos/github/luisgermr/take-home-templates/badge.svg?branch=main)](https://coveralls.io/github/luisgermr/take-home-templates?branch=main)
[![api-fastapi](https://img.shields.io/github/v/release/luisgermr/take-home-templates?filter=api-fastapi-v*&label=api-fastapi&sort=semver)](https://github.com/luisgermr/take-home-templates/releases?q=api-fastapi&expanded=true)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?logo=fastapi&logoColor=white) ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2-D71F00?logo=sqlalchemy&logoColor=white) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white) ![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json) ![uv](https://img.shields.io/badge/uv-managed-DE5FE9?logo=uv&logoColor=white)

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
