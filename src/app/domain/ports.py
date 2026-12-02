"""Ports the application depends on; infrastructure provides the adapters."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.domain.task import Task


@dataclass(frozen=True, slots=True)
class Page:
    items: list[Task]
    total: int


class TaskRepository(Protocol):
    async def save(self, task: Task) -> None: ...
    async def find_by_id(self, task_id: str) -> Task | None: ...
    async def find_page(self, limit: int, offset: int) -> Page: ...
    async def delete(self, task_id: str) -> bool: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


class IdGenerator(Protocol):
    def next(self) -> str: ...
