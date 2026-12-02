"""Adapters that implement the domain ports."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.ports import Page
from app.domain.task import Task, TaskStatus
from app.infrastructure.db import TaskRow


class SqlTaskRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, task: Task) -> None:
        await self._session.merge(
            TaskRow(
                id=task.id,
                title=task.title,
                description=task.description,
                status=task.status.value,
                created_at=task.created_at,
                updated_at=task.updated_at,
            )
        )
        await self._session.commit()

    async def find_by_id(self, task_id: str) -> Task | None:
        row = await self._session.get(TaskRow, task_id)
        return _to_domain(row) if row else None

    async def find_page(self, limit: int, offset: int) -> Page:
        rows = await self._session.scalars(
            select(TaskRow).order_by(TaskRow.created_at.desc()).limit(limit).offset(offset)
        )
        total = await self._session.scalar(select(func.count()).select_from(TaskRow))
        return Page(items=[_to_domain(r) for r in rows], total=total or 0)

    async def delete(self, task_id: str) -> bool:
        result = await self._session.execute(delete(TaskRow).where(TaskRow.id == task_id))
        await self._session.commit()
        return bool(result.rowcount)  # type: ignore[attr-defined]


def _to_domain(row: TaskRow) -> Task:
    return Task(
        id=row.id,
        title=row.title,
        description=row.description,
        status=TaskStatus(row.status),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class UuidGenerator:
    def next(self) -> str:
        return str(uuid.uuid4())
