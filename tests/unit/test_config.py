import pytest

from app.config import Settings


@pytest.mark.parametrize(
    "given",
    [
        "postgres://u:p@h:5432/d",
        "postgresql://u:p@h:5432/d",
        "postgresql+asyncpg://u:p@h:5432/d",
    ],
)
def test_database_url_is_normalized_to_asyncpg(given: str) -> None:
    assert Settings(database_url=given).database_url == "postgresql+asyncpg://u:p@h:5432/d"
