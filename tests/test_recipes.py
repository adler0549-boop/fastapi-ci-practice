from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with async_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.asyncio
async def test_create_list_and_get_recipe(client: AsyncClient) -> None:
    payload = {
        "title": "Омлет",
        "cooking_time_minutes": 10,
        "description": "Взбить яйца с молоком и пожарить.",
        "ingredients": [
            {"name": "Яйца", "amount": "2 шт."},
            {"name": "Молоко", "amount": "50 мл"},
        ],
    }

    create_resp = await client.post("/recipes", json=payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    recipe_id = created["id"]
    assert created["views"] == 0

    list_resp = await client.get("/recipes")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    detail_resp = await client.get(f"/recipes/{recipe_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["views"] == 1


@pytest.mark.asyncio
async def test_get_nonexistent_recipe_returns_404(client: AsyncClient) -> None:
    resp = await client.get("/recipes/999")
    assert resp.status_code == 404
