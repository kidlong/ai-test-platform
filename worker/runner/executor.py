import os
from datetime import datetime

from playwright.async_api import async_playwright
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.test_run import TestRun
from app.models.test_case import TestCase
from app.models.run_step import RunStep
from app.models.artifact import Artifact
from runner.actions import execute_action
from runner.artifacts import save_artifacts


async def execute_test_run(run_id: str) -> None:
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(TestRun).where(TestRun.id == run_id))
        run = result.scalar_one()

        test_result = await db.execute(select(TestCase).where(TestCase.id == run.test_id))
        test = test_result.scalar_one()

        steps = test.steps_json
        artifact_dir = f"/app/artifacts/{run_id}"
        os.makedirs(artifact_dir, exist_ok=True)

        async with async_playwright() as p:
            browser = await p[run.browser].launch(headless=run.headless)
            context = await browser.new_context(
                record_video_dir=f"{artifact_dir}/videos/",
                viewport={"width": 1280, "height": 720},
            )
            page = await context.new_page()

            for step_data in steps:
                step = RunStep(
                    run_id=run_id,
                    step_id=step_data["id"],
                    status="running",
                    started_at=datetime.utcnow(),
                )
                db.add(step)
                await db.commit()

                try:
                    await execute_action(page, step_data, step, db)
                    step.status = "passed"
                except Exception as e:
                    step.status = "failed"
                    step.error_msg = str(e)
                    screenshot_path = f"{artifact_dir}/step_{step_data['id']}_failure.png"
                    try:
                        await page.screenshot(path=screenshot_path)
                        step.screenshot_path = screenshot_path
                    except Exception:
                        pass

                step.finished_at = datetime.utcnow()
                await db.commit()

            await context.close()
            await browser.close()

        await save_artifacts(run_id, artifact_dir, db)

        steps_result = await db.execute(select(RunStep).where(RunStep.run_id == run_id))
        all_steps = steps_result.scalars().all()

        if any(s.status == "failed" for s in all_steps):
            run.status = "failed"
        else:
            run.status = "passed"

        run.finished_at = datetime.utcnow()
        await db.commit()
