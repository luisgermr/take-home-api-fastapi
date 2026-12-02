from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest

from app.application.use_cases import CreateTask, DeleteTask, GetTask, ListTasks, UpdateTask
from app.domain.ports import Page
from app.domain.task import InvalidTaskError, Task, TaskChanges, TaskNotFoundError, TaskStatus

T0 = datetime(2026, 1, 1, tzinfo=UTC)
T1 = datetime(2026, 1, 2, tzinfo=UTC)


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


@pytest.fixture
def repo() -> InMemoryRepo:
    return InMemoryRepo()


async def test_create_returns_pending_task_with_trimmed_title(repo: InMemoryRepo) -> None:
    task = await CreateTask(repo, FixedClock(), SequentialIds()).execute("  Ship it  ")
    assert task == Task("id-1", "Ship it", None, TaskStatus.PENDING, T0, T0)
    assert repo.rows["id-1"] == task


async def test_create_rejects_blank_title(repo: InMemoryRepo) -> None:
    with pytest.raises(InvalidTaskError):
        await CreateTask(repo, FixedClock(), SequentialIds()).execute("   ")


async def test_update_changes_status_and_bumps_updated_at(repo: InMemoryRepo) -> None:
    await CreateTask(repo, FixedClock(), SequentialIds()).execute("A", "desc")
    updated = await UpdateTask(repo, FixedClock(T1)).execute(
        "id-1", TaskChanges(status=TaskStatus.DONE)
    )
    assert (updated.status, updated.created_at, updated.updated_at) == (TaskStatus.DONE, T0, T1)
    assert updated.description == "desc"  # untouched when not sent


async def test_update_can_clear_description(repo: InMemoryRepo) -> None:
    await CreateTask(repo, FixedClock(), SequentialIds()).execute("A", "desc")
    changes = TaskChanges(description=None, description_set=True)
    updated = await UpdateTask(repo, FixedClock()).execute("id-1", changes)
    assert updated.description is None


async def test_list_paginates_and_counts(repo: InMemoryRepo) -> None:
    create = CreateTask(repo, FixedClock(), SequentialIds())
    for title in ("A", "B", "C"):
        await create.execute(title)
    page = await ListTasks(repo).execute(limit=2, offset=1)
    assert page.total == 3
    assert [t.title for t in page.items] == ["B", "C"]


@pytest.mark.parametrize("action", ["get", "update", "delete"])
async def test_unknown_id_raises_not_found(repo: InMemoryRepo, action: str) -> None:
    with pytest.raises(TaskNotFoundError):
        if action == "get":
            await GetTask(repo).execute("missing")
        elif action == "update":
            await UpdateTask(repo, FixedClock()).execute("missing", TaskChanges())
        else:
            await DeleteTask(repo).execute("missing")
