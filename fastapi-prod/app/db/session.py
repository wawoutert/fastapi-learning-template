import logging

from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from app.core.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    # DB_ECHO=true logs every SQL statement through the app's own logging (one line each,
    # with the request id). SQLAlchemy's built-in `echo=True` would print every line twice.
    # Never enable this in production: the logged parameters include password hashes.
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.INFO if settings.db_echo else logging.WARNING
    )
    kwargs: dict = {"pool_pre_ping": True}
    if not settings.database_url.startswith("sqlite"):
        # Connection pool sizing: per worker process. workers * (size + overflow) must stay
        # below PostgreSQL's max_connections.
        kwargs.update(pool_size=10, max_overflow=10, pool_recycle=1800)
    return create_async_engine(settings.database_url, **kwargs)


def create_sessionmaker(engine: AsyncEngine) -> async_sessionmaker:
    # expire_on_commit=False: objects stay usable after commit (needed for async + response models).
    return async_sessionmaker(engine, expire_on_commit=False)
