from datetime import datetime
from celery import shared_task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models.test_run import TestRun
from app.metrics import test_runs_total, test_run_duration_seconds
import time


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def execute_test_run(self, run_id: str):
    import asyncio
    asyncio.run(_execute(run_id))


async def _execute(run_id: str):
    start_time = time.time()
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(TestRun).where(TestRun.id == run_id))
        run = result.scalar_one_or_none()
        if not run:
            raise ValueError(f"Run {run_id} not found")

        run.status = "running"
        run.started_at = datetime.utcnow()
        await db.commit()

        try:
            from runner.executor import execute_test_run as worker_execute
            await worker_execute(run_id)
            run.status = "passed"
            test_runs_total.labels(status="passed", browser=run.browser).inc()
        except Exception as e:
            run.status = "failed"
            test_runs_total.labels(status="failed", browser=run.browser).inc()
            raise self.retry(exc=e)
        finally:
            run.finished_at = datetime.utcnow()
            await db.commit()
            test_run_duration_seconds.labels(browser=run.browser).observe(time.time() - start_time)
