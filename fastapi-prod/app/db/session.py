from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.core.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    kwargs: dict = {"echo": settings.db_echo, "pool_pre_ping": True}
    if not settings.database_url.startswith("sqlite"):
        # Connection pool sizing: per worker process. workers * (size + overflow) must stay
        # below PostgreSQL's max_connections.
        kwargs.update(pool_size=10, max_overflow=10, pool_recycle=1800)
    return create_async_engine(settings.database_url, **kwargs)


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker:
    # expire_on_commit=False: objects stay usable after commit (needed for async + response models).
    return async_sessionmaker(engine, expire_on_commit=False)
