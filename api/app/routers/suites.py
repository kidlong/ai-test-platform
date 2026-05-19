"""Test suite router."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models.suite import TestSuite
from app.models.user import User
from app.schemas import SuiteCreate, SuiteOut, SuiteUpdate

router = APIRouter(tags=["suites"])


@router.post("/suites", response_model=SuiteOut)
async def create_suite(
    data: SuiteCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SuiteOut:
    suite = TestSuite(
        name=data.name,
        description=data.description,
        base_url=str(data.base_url),
        owner_id=current_user.id,
    )
    db.add(suite)
    await db.commit()
    await db.refresh(suite)
    return SuiteOut.model_validate(suite)


@router.get("/suites", response_model=list[SuiteOut])
async def list_suites(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[SuiteOut]:
    result = await db.execute(
        select(TestSuite).where(TestSuite.owner_id == current_user.id)
    )
    suites = result.scalars().all()
    return [SuiteOut.model_validate(s) for s in suites]


@router.get("/suites/{suite_id}", response_model=SuiteOut)
async def get_suite(
    suite_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SuiteOut:
    result = await db.execute(
        select(TestSuite).where(
            TestSuite.id == suite_id,
            TestSuite.owner_id == current_user.id,
        )
    )
    suite = result.scalar_one_or_none()
    if not suite:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suite not found",
        )
    return SuiteOut.model_validate(suite)


@router.patch("/suites/{suite_id}", response_model=SuiteOut)
async def update_suite(
    suite_id: str,
    data: SuiteUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> SuiteOut:
    result = await db.execute(
        select(TestSuite).where(
            TestSuite.id == suite_id,
            TestSuite.owner_id == current_user.id,
        )
    )
    suite = result.scalar_one_or_none()
    if not suite:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suite not found",
        )
    if data.name is not None:
        suite.name = data.name
    if data.description is not None:
        suite.description = data.description
    if data.base_url is not None:
        suite.base_url = str(data.base_url)
    await db.commit()
    await db.refresh(suite)
    return SuiteOut.model_validate(suite)
