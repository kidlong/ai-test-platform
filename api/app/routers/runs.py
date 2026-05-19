"""Test run router."""

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models.test_run import TestRun
from app.models.user import User
from app.schemas import RunCreate, RunOut, RunStatusOut
from app.services import RunService

router = APIRouter(tags=["runs"])


@router.post("/runs", response_model=RunOut)
async def create_run(
    data: RunCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    idempotency_key: Annotated[str | None, Header()] = None,
) -> RunOut:
    service = RunService(db)
    try:
        run = await service.enqueue_run(
            test_id=data.test_id,
            triggered_by=str(current_user.id),
            browser=data.browser,
            headless=data.headless,
            env_vars=data.env_vars,
            idempotency_key=idempotency_key,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return RunOut.model_validate(run)


@router.get("/runs/{run_id}", response_model=RunOut)
async def get_run(
    run_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RunOut:
    result = await db.execute(
        select(TestRun).where(TestRun.id == run_id)
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Run not found",
        )
    return RunOut.model_validate(run)


@router.get("/runs/{run_id}/status", response_model=RunStatusOut)
async def get_run_status(
    run_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> RunStatusOut:
    service = RunService(db)
    try:
        status_data = await service.get_run_status(run_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return RunStatusOut.model_validate(status_data)
