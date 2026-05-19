from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.services.test_service import TestService
from app.services.run_service import RunService
from app.services.report_service import ReportService
from app.services.llm_orchestrator import LLMOrchestrator


async def create_test_suite(name: str, description: str, base_url: str) -> dict[str, Any]:
    from app.models.suite import TestSuite

    async with AsyncSessionLocal() as db:
        suite = TestSuite(name=name, description=description, base_url=base_url, owner_id=None)
        db.add(suite)
        await db.commit()
        await db.refresh(suite)
        return {"suite_id": str(suite.id)}


async def create_test_case(suite_id: str, name: str, natural_language_spec: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        service = TestService(db)
        test = await service.create_test_case(suite_id, name, natural_language_spec)
        return {"test_id": str(test.id), "steps_json": test.steps_json}


async def run_test(test_id: str, browser: str = "chromium", headless: bool = True, env_vars: dict | None = None) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        service = RunService(db)
        run = await service.enqueue_run(test_id, None, browser, headless, env_vars)
        return {"run_id": str(run.id)}


async def get_run_status(run_id: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        service = RunService(db)
        return await service.get_run_status(run_id)


async def get_run_report(run_id: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        service = ReportService(db)
        return await service.get_run_report(run_id)


async def list_tests(suite_id: str | None = None) -> dict[str, Any]:
    from sqlalchemy import select
    from app.models.test_case import TestCase

    async with AsyncSessionLocal() as db:
        query = select(TestCase)
        if suite_id:
            query = query.where(TestCase.suite_id == suite_id)
        result = await db.execute(query)
        tests = result.scalars().all()
        return {"tests": [{"id": str(t.id), "name": t.name} for t in tests]}


async def list_runs(test_id: str | None = None, status: str | None = None) -> dict[str, Any]:
    from sqlalchemy import select
    from app.models.test_run import TestRun

    async with AsyncSessionLocal() as db:
        query = select(TestRun)
        if test_id:
            query = query.where(TestRun.test_id == test_id)
        if status:
            query = query.where(TestRun.status == status)
        result = await db.execute(query)
        runs = result.scalars().all()
        return {"runs": [{"id": str(r.id), "status": r.status} for r in runs]}


async def analyze_failure(run_id: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        orchestrator = LLMOrchestrator(db)
        return await orchestrator.analyze_failure(run_id)


async def self_heal_test(test_id: str, run_id: str) -> dict[str, Any]:
    async with AsyncSessionLocal() as db:
        orchestrator = LLMOrchestrator(db)
        return await orchestrator.self_heal_test(test_id, run_id)
