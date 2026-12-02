"""Seed demo data: `uv run python -m app.seed` (container: `python -m app.seed`)."""

import asyncio

import structlog

from app.application.seed import seed_tasks
from app.application.use_cases import CreateTask, ListTasks
from app.config import Settings
from app.infrastructure.adapters import SqlTaskRepository, SystemClock, UuidGenerator
from app.infrastructure.db import Database
from app.logging import configure_logging


async def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level, settings.log_format)
    db = Database(settings.database_url)
    try:
        async for session in db.session():
            repo = SqlTaskRepository(session)
            created = await seed_tasks(
                ListTasks(repo), CreateTask(repo, SystemClock(), UuidGenerator())
            )
    finally:
        await db.dispose()
    structlog.get_logger().info("seed", created=created, skipped=created == 0)


if __name__ == "__main__":
    asyncio.run(main())
