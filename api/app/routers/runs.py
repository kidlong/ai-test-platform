from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.test_run import TestRun
from app.schemas.test_run import RunCreate, RunOut, RunStatusOut
from app.services.run_service import RunService

router = APIRouter(prefix="/runs", tags=["runs"])

@router.post("", response_model=RunOut)
async def create_run(data: RunCreate, idempotency_key: str | None = Header(None), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = RunService(db)
    run = await service.enqueue_run(test_id=data.test_id, triggered_by=str(user.id), browser=data.browser, headless=data.headless, env_vars=data.env_vars, idempotency_key=idempotency_key)
    return run

@router.get("/{run_id}", response_model=RunOut)
async def get_run(run_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TestRun).where(TestRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise ValueError("Run not found")
    return run

@router.get("/{run_id}/status", response_model=RunStatusOut)
async def get_run_status(run_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = RunService(db)
    return await service.get_run_status(run_id)
