"""Routers package."""

from app.routers.api_keys import router as api_keys_router
from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.reports import router as reports_router
from app.routers.runs import router as runs_router
from app.routers.suites import router as suites_router
from app.routers.tests import router as tests_router

__all__ = [
    "api_keys_router",
    "auth_router",
    "health_router",
    "reports_router",
    "runs_router",
    "suites_router",
    "tests_router",
]
