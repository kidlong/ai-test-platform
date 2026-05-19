"""Celery task for executing test runs."""

import asyncio
import time
from datetime import datetime

from celery.exceptions import MaxRetriesExceededError
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.metrics import celery_tasks_total, test_run_duration_seconds, test_runs_total
from app.models.test_run import TestRun
from app.runner.executor import execute_test_run as run_executor
from app.tasks.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def execute_test_run(self, run_id: str):
    """Execute a test run asynchronously.

    Sets the run status to *running*, delegates to the browser executor,
    handles retries on failure, and updates Prometheus metrics.
    """
    try:
        asyncio.run(_run_test(run_id))
    except Exception as exc:
        try:
            raise self.retry(exc=exc)
        except MaxRetriesExceededError:
            raise


async def _run_test(run_id: str):
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(TestRun).where(TestRun.id == run_id))
        run = result.scalar_one_or_none()
        if not run:
            raise ValueError(f"Run {run_id} not found")

        run.status = "running"
        run.started_at = datetime.utcnow()
        await db.commit()

        start_time = time.time()
        try:
            await run_executor(run_id)
            run.status = "passed"
            test_runs_total.labels(status="passed", browser=run.browser).inc()
        except Exception:
            run.status = "failed"
            test_runs_total.labels(status="failed", browser=run.browser).inc()
            raise
        finally:
            duration = time.time() - start_time
            test_run_duration_seconds.labels(browser=run.browser).observe(duration)
            run.finished_at = datetime.utcnow()
            await db.commit()
            celery_tasks_total.labels(
                task_name="execute_test_run", status=run.status
            ).inc()
