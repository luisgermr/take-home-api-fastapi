"""HTTP adapter: translates requests to use cases. Wiring happens via FastAPI dependencies."""

from collections.abc import AsyncIterator
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases import CreateTask, DeleteTask, GetTask, ListTasks, UpdateTask
from app.domain.ports import TaskRepository
from app.domain.task import TaskChanges
from app.infrastructure.adapters import SqlTaskRepository, SystemClock, UuidGenerator
from app.infrastructure.db import Database
from app.presentation.schemas import CreateTaskIn, TaskOut, TaskPageOut, UpdateTaskIn


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    db: Database = request.app.state.db
    async for session in db.session():
        yield session


Session = Annotated[AsyncSession, Depends(get_session)]


def get_repo(session: Session) -> TaskRepository:
    return SqlTaskRepository(session)


Repo = Annotated[TaskRepository, Depends(get_repo)]

tasks = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])
health = APIRouter(prefix="/api", tags=["health"])
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Task not found"}}


@tasks.post("", status_code=status.HTTP_201_CREATED)
async def create_task(body: CreateTaskIn, repo: Repo) -> TaskOut:
    task = await CreateTask(repo, SystemClock(), UuidGenerator()).execute(
        body.title, body.description
    )
    return TaskOut.of(task)


@tasks.get("")
async def list_tasks(
    repo: Repo,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TaskPageOut:
    page = await ListTasks(repo).execute(limit, offset)
    return TaskPageOut(
        items=[TaskOut.of(t) for t in page.items], total=page.total, limit=limit, offset=offset
    )


@tasks.get("/{task_id}", responses=NOT_FOUND)
async def get_task(task_id: UUID, repo: Repo) -> TaskOut:
    return TaskOut.of(await GetTask(repo).execute(str(task_id)))


@tasks.patch("/{task_id}", responses=NOT_FOUND)
async def update_task(task_id: UUID, body: UpdateTaskIn, repo: Repo) -> TaskOut:
    changes = TaskChanges(
        title=body.title,
        description=body.description,
        description_set="description" in body.model_fields_set,
        status=body.status,
    )
    return TaskOut.of(await UpdateTask(repo, SystemClock()).execute(str(task_id), changes))


@tasks.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
async def delete_task(task_id: UUID, repo: Repo) -> None:
    await DeleteTask(repo).execute(str(task_id))


@health.get("/health")
async def check_health(session: Session) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "db": "up"}
