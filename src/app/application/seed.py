"""Idempotent demo data, created through the CreateTask use case (same domain rules)."""

from app.application.use_cases import CreateTask, ListTasks

SAMPLE_TASKS = [
    ("Read the challenge statement", "List requirements and open questions"),
    ("Design the API contract", "Endpoints, status codes and error format"),
    ("Write the README", "Setup, decisions and trade-offs"),
]


async def seed_tasks(list_tasks: ListTasks, create_task: CreateTask) -> int:
    """Seeds only an empty table. Returns how many tasks were created."""
    if (await list_tasks.execute(limit=1, offset=0)).total > 0:
        return 0
    for title, description in SAMPLE_TASKS:
        await create_task.execute(title, description)
    return len(SAMPLE_TASKS)
