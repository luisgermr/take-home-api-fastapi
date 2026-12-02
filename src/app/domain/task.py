"""Domain entity and errors: plain Python, no framework or ORM imports."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum


class TaskStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class InvalidTaskError(ValueError):
    pass


class TaskNotFoundError(LookupError):
    def __init__(self, task_id: str) -> None:
        super().__init__(f"Task {task_id} not found")


@dataclass(frozen=True, slots=True)
class Task:
    id: str
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(cls, *, id: str, title: str, description: str | None, now: datetime) -> Task:
        return cls(
            id=id,
            title=_valid_title(title),
            description=description,
            status=TaskStatus.PENDING,
            created_at=now,
            updated_at=now,
        )

    def update(self, changes: TaskChanges, now: datetime) -> Task:
        return replace(
            self,
            title=_valid_title(changes.title) if changes.title is not None else self.title,
            description=(changes.description if changes.description_set else self.description),
            status=changes.status or self.status,
            updated_at=now,
        )


@dataclass(frozen=True, slots=True)
class TaskChanges:
    title: str | None = None
    description: str | None = None
    description_set: bool = False  # distinguishes "set to null" from "not sent"
    status: TaskStatus | None = None


def _valid_title(title: str) -> str:
    stripped = title.strip()
    if not stripped:
        raise InvalidTaskError("title must not be empty")
    return stripped
