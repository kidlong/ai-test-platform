"""FastAPI main application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.config import settings
from app.database import engine
from app.mcp_server import create_mcp_app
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
    title="AI Web Automation Testing Platform",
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

app.include_router(auth_router)
app.include_router(health_router)
app.include_router(suites_router)
app.include_router(tests_router)
app.include_router(runs_router)
app.include_router(reports_router)
app.include_router(api_keys_router)

app.mount("/metrics", make_asgi_app())
app.mount("/mcp", create_mcp_app())


def main() -> None:
    """Entrypoint for the CLI runner."""
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.app_env == "development",
    )
