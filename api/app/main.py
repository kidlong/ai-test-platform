"""FastAPI main application."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from prometheus_client import make_asgi_app
from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal, engine
from app.mcp_server import create_mcp_app
from app.models.test_run import TestRun
from app.rate_limit import RateLimitMiddleware
from app.routers import (
    api_keys_router,
    auth_router,
    health_router,
    reports_router,
    runs_router,
    suites_router,
    tests_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    yield
    await engine.dispose()


app = FastAPI(
    title="AI Test Automation Testing Platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.app_env == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, requests_per_minute=100)

app.include_router(auth_router)
app.include_router(health_router)
app.include_router(suites_router)
app.include_router(tests_router)
app.include_router(runs_router)
app.include_router(reports_router)
app.include_router(api_keys_router)

app.mount("/metrics", make_asgi_app())
app.mount("/mcp", create_mcp_app())


@app.get("/runs/{run_id}/stream")
async def stream_run(run_id: str):
    """SSE endpoint for live run updates."""

    async def event_generator():
        last_status = None
        while True:
            async with AsyncSessionLocal() as db:
                result = await db.execute(select(TestRun).where(TestRun.id == run_id))
                run = result.scalar_one_or_none()
                if run and run.status != last_status:
                    last_status = run.status
                    yield f"data: {{\"status\": \"{run.status}\", \"run_id\": \"{run_id}\"}}\n\n"
                if run and run.status in ("passed", "failed", "cancelled"):
                    yield f"data: {{\"status\": \"{run.status}\", \"run_id\": \"{run_id}\", \"done\": true}}\n\n"
                    break
            await asyncio.sleep(2)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


def main() -> None:
    """Entrypoint for the CLI runner."""
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.app_env == "development",
    )
