from app.application.seed import SAMPLE_TASKS, seed_tasks
from app.application.use_cases import CreateTask, ListTasks
from tests.fakes import FixedClock, InMemoryRepo, SequentialIds


async def test_seeds_an_empty_table_through_create_task() -> None:
    repo = InMemoryRepo()
    created = await seed_tasks(ListTasks(repo), CreateTask(repo, FixedClock(), SequentialIds()))
    assert created == len(SAMPLE_TASKS)
    assert [t.title for t in repo.rows.values()] == [title for title, _ in SAMPLE_TASKS]


async def test_is_idempotent() -> None:
    repo = InMemoryRepo()
    create = CreateTask(repo, FixedClock(), SequentialIds())
    await seed_tasks(ListTasks(repo), create)
    assert await seed_tasks(ListTasks(repo), create) == 0
    assert len(repo.rows) == len(SAMPLE_TASKS)
