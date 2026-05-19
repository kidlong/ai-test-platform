from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.test_run import TestRun
from app.models.run_step import RunStep
from app.models.artifact import Artifact


class ReportService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_run_report(self, run_id: str) -> dict:
        run_result = await self.db.execute(select(TestRun).where(TestRun.id == run_id))
        run = run_result.scalar_one_or_none()
        if not run:
            raise ValueError("Run not found")
        steps_result = await self.db.execute(select(RunStep).where(RunStep.run_id == run_id))
        steps = steps_result.scalars().all()
        artifacts_result = await self.db.execute(select(Artifact).where(Artifact.run_id == run_id))
        artifacts = artifacts_result.scalars().all()
        return {
            "id": str(run.id), "status": run.status, "browser": run.browser, "headless": run.headless,
            "started_at": run.started_at.isoformat() if run.started_at else None,
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
            "summary": {"total_steps": len(steps), "passed": sum(1 for s in steps if s.status == "passed"), "failed": sum(1 for s in steps if s.status == "failed"), "healed": sum(1 for s in steps if s.healed)},
            "steps": [{"step_id": s.step_id, "status": s.status, "error_msg": s.error_msg, "healed": s.healed, "original_selector": s.original_selector, "healed_selector": s.healed_selector} for s in steps],
            "artifacts": [{"id": str(a.id), "type": a.type, "path": a.path, "url": a.url, "size_bytes": a.size_bytes} for a in artifacts],
        }
