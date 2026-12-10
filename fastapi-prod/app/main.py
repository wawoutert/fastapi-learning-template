"""Application factory.

`create_app(settings)` builds a fresh app; tests call it with test settings, while
uvicorn imports the module-level `app` below.
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, health, tasks, playground
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import request_context_middleware
from app.db.session import create_engine, create_sessionmaker

logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Startup: create shared resources once per worker process.
    settings: Settings = app.state.settings
    app.state.engine = create_engine(settings)
    app.state.sessionmaker = create_sessionmaker(app.state.engine)
    logger.info("Starting %s (%s)", settings.app_name, settings.environment)
    yield
    # Shutdown: release connections cleanly so the DB doesn't see dropped sockets.
    await app.state.engine.dispose()
    logger.info("Shutdown complete")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level, json_logs=settings.environment != "local")

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        lifespan=lifespan,
        # Don't publish interactive docs/schema in production unless you mean to.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.state.settings = settings

    # Middleware: the last one added runs first (outermost).
    app.middleware("http")(request_context_middleware)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_exception_handlers(app)

    api_v1 = APIRouter(prefix="/api/v1")  # versioned so you can ship /v2 without breaking clients
    api_v1.include_router(auth.router)
    api_v1.include_router(tasks.router)
    api_v1.include_router(playground.router)
    app.include_router(api_v1)
    app.include_router(health.router)
    return app


app = create_app()
