"""In-memory fakes of the domain ports, shared by unit tests."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.domain.ports import Page
from app.domain.task import Task

T0 = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass
class InMemoryRepo:
    rows: dict[str, Task] = field(default_factory=dict)

    async def save(self, task: Task) -> None:
        self.rows[task.id] = task

    async def find_by_id(self, task_id: str) -> Task | None:
        return self.rows.get(task_id)

    async def find_page(self, limit: int, offset: int) -> Page:
        items = list(self.rows.values())
        return Page(items=items[offset : offset + limit], total=len(items))

    async def delete(self, task_id: str) -> bool:
        return self.rows.pop(task_id, None) is not None


@dataclass
class FixedClock:
    value: datetime = T0

    def now(self) -> datetime:
        return self.value


@dataclass
class SequentialIds:
    n: int = 0

    def next(self) -> str:
        self.n += 1
        return f"id-{self.n}"
