from app.routers.auth import router as auth_router
from app.routers.health import router as health_router
from app.routers.suites import router as suites_router
from app.routers.tests import router as tests_router
from app.routers.runs import router as runs_router
from app.routers.reports import router as reports_router
from app.routers.api_keys import router as api_keys_router

__all__ = ["auth_router", "health_router", "suites_router", "tests_router", "runs_router", "reports_router", "api_keys_router"]
