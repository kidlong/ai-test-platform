"""MCP tool definitions for the AI Test Platform."""

import uuid
from typing import Any

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.suite import TestSuite
from app.models.test_case import TestCase
from app.models.test_run import TestRun
from app.services import TestService, RunService, ReportService
from app.services.llm_orchestrator import LLMOrchestrator

# System owner UUID for MCP-created resources
SYSTEM_OWNER_ID = uuid.UUID("00000000-0000-0000-0000-000000000000")


async def create_test_suite(name: str, description: str | None = None, base_url: str = "") -> dict[str, Any]:
    """Create a new test suite."""
    async with AsyncSessionLocal() as db:
        suite = TestSuite(
            name=name,
            description=description,
            base_url=base_url,
            owner_id=SYSTEM_OWNER_ID,
        )
        db.add(suite)
        await db.commit()
        await db.refresh(suite)
        return {"suite_id": str(suite.id)}


async def create_test_case(suite_id: str, name: str, natural_language_spec: str) -> dict[str, Any]:
    """Create a new test case with LLM-generated steps."""
    async with AsyncSessionLocal() as db:
        service = TestService(db)
        test = await service.create_test_case(suite_id, name, natural_language_spec)
        return {"test_id": str(test.id), "steps_json": test.steps_json}


async def run_test(
    test_id: str,
    browser: str = "chromium",
    headless: bool = True,
    env_vars: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Enqueue a test run via Celery."""
    async with AsyncSessionLocal() as db:
        service = RunService(db)
        run = await service.enqueue_run(
            test_id=test_id,
            triggered_by=None,
            browser=browser,
            headless=headless,
            env_vars=env_vars,
        )
        return {"run_id": str(run.id)}


async def get_run_status(run_id: str) -> dict[str, Any]:
    """Get the current status of a test run."""
    async with AsyncSessionLocal() as db:
        service = RunService(db)
        return await service.get_run_status(run_id)


async def get_run_report(run_id: str) -> dict[str, Any]:
    """Get the full report for a completed test run."""
    async with AsyncSessionLocal() as db:
        service = ReportService(db)
        return await service.get_run_report(run_id)


async def list_tests(suite_id: str | None = None) -> dict[str, Any]:
    """List test cases, optionally filtered by suite."""
    async with AsyncSessionLocal() as db:
        query = select(TestCase)
        if suite_id:
            query = query.where(TestCase.suite_id == suite_id)
        result = await db.execute(query)
        tests = result.scalars().all()
        return {
            "tests": [
                {
                    "id": str(t.id),
                    "name": t.name,
                    "suite_id": str(t.suite_id),
                    "natural_language_spec": t.natural_language_spec,
                    "selectors_version": t.selectors_version,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in tests
            ]
        }


async def list_runs(test_id: str | None = None, status: str | None = None) -> dict[str, Any]:
    """List test runs, optionally filtered by test case or status."""
    async with AsyncSessionLocal() as db:
        query = select(TestRun)
        if test_id:
            query = query.where(TestRun.test_id == test_id)
        if status:
            query = query.where(TestRun.status == status)
        result = await db.execute(query)
        runs = result.scalars().all()
        return {
            "runs": [
                {
                    "id": str(r.id),
                    "test_id": str(r.test_id),
                    "status": r.status,
                    "browser": r.browser,
                    "headless": r.headless,
                    "started_at": r.started_at.isoformat() if r.started_at else None,
                    "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in runs
            ]
        }


async def analyze_failure(run_id: str) -> dict[str, Any]:
    """Analyze a failed test run using the LLM orchestrator."""
    async with AsyncSessionLocal() as db:
        orchestrator = LLMOrchestrator(db)
        return await orchestrator.analyze_failure(run_id)


async def self_heal_test(test_id: str, run_id: str) -> dict[str, Any]:
    """Self-heal a test case based on a previous failed run."""
    async with AsyncSessionLocal() as db:
        orchestrator = LLMOrchestrator(db)
        return await orchestrator.self_heal_test(test_id, run_id)
