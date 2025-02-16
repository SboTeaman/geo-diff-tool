import json
import os
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://gis_user:testpassword@localhost:5432/gis_pipeline_test",
)
TEST_API_KEY = os.environ.get("TEST_API_KEY", "test-api-key")

os.environ["API_KEY"] = TEST_API_KEY
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

from src.api.dependencies import _request_log, get_db_dep  # noqa: E402
from src.api.routes import app  # noqa: E402
from src.database import Base  # noqa: E402
from src.logging_config import configure_logging  # noqa: E402

configure_logging()


@pytest_asyncio.fixture
async def test_db_session() -> AsyncGenerator[AsyncSession, None]:
    # Create the engine inside the fixture so it binds to the current event loop.
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception:
        pass
    try:
        async with engine.connect() as conn:
            await conn.begin()
            async with AsyncSession(
                conn,
                expire_on_commit=False,
                autoflush=False,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
                await session.rollback()
            await conn.rollback()
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def test_client(test_db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield test_db_session

    app.dependency_overrides[get_db_dep] = override_get_db

    # Reset rate limiter state so tests don't bleed into each other
    _request_log.clear()

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"x-api-key": TEST_API_KEY},
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest.fixture
def sample_geojson() -> dict[str, Any]:
    fixtures_dir = Path(__file__).parent / "fixtures"
    with open(fixtures_dir / "sample.geojson") as f:
        return json.load(f)


@pytest.fixture
def sample_geojson_path() -> Path:
    return Path(__file__).parent / "fixtures" / "sample.geojson"
