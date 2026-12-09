from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from app.core.config import Settings
from app.db.base import Base
from app.main import create_app


@pytest.fixture
async def app(tmp_path) -> AsyncIterator[FastAPI]:
    """A fresh app + empty database for every test: tests never depend on each other.

    Use this fixture directly when a test needs the database itself, e.g.
    `async with app.state.sessionmaker() as session: ...`
    """
    settings = Settings(
        _env_file=None,  # tests must not depend on your personal .env
        environment="test",
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}",
        jwt_secret=SecretStr("test-secret-at-least-32-bytes-long!!"),
    )
    app = create_app(settings)
    async with app.router.lifespan_context(app):  # run startup/shutdown like a real server
        async with app.state.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield app


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    """An HTTP client that calls the app directly: no real server, no network."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def register_and_login(
    client: AsyncClient, email: str, password: str = "s3cret-pass"
) -> dict:
    r = await client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert r.status_code == 201, r.text
    r = await client.post("/api/v1/auth/token", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
async def auth_headers(client: AsyncClient) -> dict:
    return await register_and_login(client, "alice@example.com")
