"""Health probes for load balancers / Kubernetes.

- liveness:  "is the process alive?"  (restart me if not) - never touch dependencies here
- readiness: "can I serve traffic?"   (stop routing to me if not) - check the database
"""

import logging

from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import SessionDep
from app.core.exceptions import error_response

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def ready(session: SessionDep):
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Readiness check failed")
        return error_response(503, "not_ready", "Database unavailable")
    return {"status": "ok"}
