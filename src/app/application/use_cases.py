"""Use cases: one class per action (SRP), depending only on ports (DIP)."""

from dataclasses import dataclass

from app.domain.ports import Clock, IdGenerator, Page, TaskRepository
from app.domain.task import Task, TaskChanges, TaskNotFoundError


@dataclass(frozen=True, slots=True)
class CreateTask:
    repo: TaskRepository
    clock: Clock
    ids: IdGenerator

    async def execute(self, title: str, description: str | None = None) -> Task:
        task = Task.create(
            id=self.ids.next(), title=title, description=description, now=self.clock.now()
        )
        await self.repo.save(task)
        return task


@dataclass(frozen=True, slots=True)
class ListTasks:
    repo: TaskRepository

    async def execute(self, limit: int, offset: int) -> Page:
        return await self.repo.find_page(limit, offset)


@dataclass(frozen=True, slots=True)
class GetTask:
    repo: TaskRepository

    async def execute(self, task_id: str) -> Task:
        task = await self.repo.find_by_id(task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task


@dataclass(frozen=True, slots=True)
class UpdateTask:
    repo: TaskRepository
    clock: Clock

    async def execute(self, task_id: str, changes: TaskChanges) -> Task:
        task = await GetTask(self.repo).execute(task_id)
        updated = task.update(changes, self.clock.now())
        await self.repo.save(updated)
        return updated


@dataclass(frozen=True, slots=True)
class DeleteTask:
    repo: TaskRepository

    async def execute(self, task_id: str) -> None:
        if not await self.repo.delete(task_id):
            raise TaskNotFoundError(task_id)
