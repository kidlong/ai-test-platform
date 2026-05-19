from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.llm import get_provider
from app.models.test_run import TestRun
from app.models.run_step import RunStep
from app.models.artifact import Artifact


class LLMOrchestrator:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def analyze_failure(self, run_id: str) -> dict[str, Any]:
        provider = get_provider()
        run_result = await self.db.execute(select(TestRun).where(TestRun.id == run_id))
        run = run_result.scalar_one_or_none()
        if not run:
            raise ValueError("Run not found")
        steps_result = await self.db.execute(select(RunStep).where(RunStep.run_id == run_id))
        steps = steps_result.scalars().all()
        artifacts_result = await self.db.execute(select(Artifact).where(Artifact.run_id == run_id, Artifact.type == "screenshot"))
        screenshots = artifacts_result.scalars().all()
        context = {"test_id": str(run.test_id), "status": run.status, "browser": run.browser, "steps": [{"step_id": s.step_id, "status": s.status, "error_msg": s.error_msg} for s in steps], "screenshot_count": len(screenshots)}
        return await provider.analyze_failure(context)
    
    async def self_heal_test(self, test_id: str, run_id: str) -> dict[str, Any]:
        from app.models.test_case import TestCase
        provider = get_provider()
        run_result = await self.db.execute(select(TestRun).where(TestRun.id == run_id))
        run = run_result.scalar_one_or_none()
        if not run:
            raise ValueError("Run not found")
        test_result = await self.db.execute(select(TestCase).where(TestCase.id == test_id))
        test = test_result.scalar_one_or_none()
        if not test:
            raise ValueError("Test case not found")
        steps_result = await self.db.execute(select(RunStep).where(RunStep.run_id == run_id, RunStep.healed == True))
        healed_steps = steps_result.scalars().all()
        changes = []
        steps_json = list(test.steps_json)
        for healed in healed_steps:
            for step in steps_json:
                if step.get("id") == healed.step_id and healed.healed_selector:
                    original = step.get("target", {}).get("value", "")
                    step["target"]["value"] = healed.healed_selector
                    changes.append({"step_id": healed.step_id, "original": original, "healed": healed.healed_selector})
        test.steps_json = steps_json
        test.selectors_version += 1
        await self.db.commit()
        return {"healed_steps": steps_json, "changes": changes}
