"""Per-request context: request ID, access log with latency, and a last-resort 500 handler."""

import logging
import time
import uuid

from fastapi import Request, Response

from app.core.exceptions import error_response
from app.core.logging import request_id_ctx

logger = logging.getLogger("app.request")


async def request_context_middleware(request: Request, call_next) -> Response:
    # Reuse an upstream ID (load balancer / gateway) if present so traces line up end-to-end.
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    request_id_ctx.set(request_id)
    start = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        # Never leak a stack trace to clients; log it with the request ID instead.
        logger.exception("Unhandled error")
        response = error_response(500, "internal_error", "Internal server error")

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request",
        extra={
            "fields": {
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    return response
