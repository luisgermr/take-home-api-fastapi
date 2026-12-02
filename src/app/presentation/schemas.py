"""HTTP contract (camelCase JSON), identical to the NestJS template so the same front works."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from app.domain.task import Task, TaskStatus


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class CreateTaskIn(Schema):
    title: str = Field(min_length=1, max_length=200, examples=["Write the README"])
    description: str | None = None


class UpdateTaskIn(Schema):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None


class TaskOut(Schema):
    id: str
    title: str
    description: str | None
    status: TaskStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, task: Task) -> "TaskOut":
        return cls(
            id=task.id,
            title=task.title,
            description=task.description,
            status=task.status,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )


class TaskPageOut(Schema):
    items: list[TaskOut]
    total: int
    limit: int
    offset: int
