from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from app.config import settings
from app.database import engine, Base
from app.logging_conf import configure_logging
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.suites import router as suites_router
from app.routers.tests import router as tests_router
from app.routers.runs import router as runs_router
from app.routers.reports import router as reports_router
from app.routers.api_keys import router as api_keys_router
from app.mcp_server import create_mcp_app

configure_logging()

app = FastAPI(title="AI Test Platform API", version="0.1.0")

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

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

mcp_app = create_mcp_app()
app.mount("/mcp", mcp_app)


@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        pass


@app.on_event("shutdown")
async def shutdown():
    await engine.dispose()
