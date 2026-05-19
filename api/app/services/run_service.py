from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.test_run import TestRun
from app.models.test_case import TestCase
from app.tasks.celery_app import celery_app


class RunService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def enqueue_run(self, test_id: str, triggered_by: str | None, browser: str = "chromium", headless: bool = True, env_vars: dict | None = None, idempotency_key: str | None = None) -> TestRun:
        test_result = await self.db.execute(select(TestCase).where(TestCase.id == test_id))
        test = test_result.scalar_one_or_none()
        if not test:
            raise ValueError("Test case not found")
        run = TestRun(test_id=test_id, status="pending", browser=browser, headless=headless, env_vars=env_vars or {}, triggered_by=triggered_by, idempotency_key=idempotency_key)
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        celery_app.send_task("app.tasks.run_test.execute_test_run", args=[str(run.id)])
        return run
    
    async def get_run_status(self, run_id: str) -> dict:
        result = await self.db.execute(select(TestRun).where(TestRun.id == run_id))
        run = result.scalar_one_or_none()
        if not run:
            raise ValueError("Run not found")
        from app.models.run_step import RunStep
        steps_result = await self.db.execute(select(RunStep).where(RunStep.run_id == run_id))
        steps = steps_result.scalars().all()
        total = len(steps)
        passed = sum(1 for s in steps if s.status == "passed")
        progress_pct = (passed / total * 100) if total > 0 else 0.0
        current_step = next((s.step_id for s in steps if s.status == "running"), None)
        return {
            "id": str(run.id), "status": run.status, "progress_pct": round(progress_pct, 1),
            "current_step": current_step,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        }
