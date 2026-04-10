import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request
import uvicorn

from app.logging_config import request_id_ctx, setup_logging
from app.routers import router

setup_logging()
logger = logging.getLogger("app.main")

app = FastAPI(title="FastAPI PostgreSQL Learning Project")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid4()))
    token = request_id_ctx.set(request_id)

    start_time = time.perf_counter()

    logger.info(
        "Request started method=%s path=%s client=%s",
        request.method,
        request.url.path,
        request.client.host if request.client else "-",
    )

    try:
        response = await call_next(request)
    except Exception:
        logger.exception(
            "Unhandled exception method=%s path=%s",
            request.method,
            request.url.path,
        )
        raise
    else:
        duration_ms = (time.perf_counter() - start_time) * 1000
        response.headers["X-Request-ID"] = request_id

        logger.info(
            "Request finished method=%s path=%s status_code=%s duration_ms=%.2f",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response
    finally:
        request_id_ctx.reset(token)


@app.get("/health")
def healthcheck():
    logger.info("Healthcheck called")
    return {"status": "ok"}


app.include_router(router)


if __name__ == "__main__":
    uvicorn.run("main:app", reload=True)
