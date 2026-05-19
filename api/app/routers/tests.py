"""Test case router."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.llm import get_provider
from app.models.suite import TestSuite
from app.models.test_case import TestCase
from app.models.user import User
from app.schemas import (
    GenerateStepsRequest,
    TestCaseCreate,
    TestCaseOut,
    TestCaseUpdate,
)
from app.services import TestService

router = APIRouter(tags=["tests"])


@router.post("/tests", response_model=TestCaseOut)
async def create_test(
    data: TestCaseCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TestCaseOut:
    service = TestService(db)
    try:
        test = await service.create_test_case(
            suite_id=data.suite_id,
            name=data.name,
            natural_language_spec=data.natural_language_spec,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return TestCaseOut.model_validate(test)


@router.get("/tests", response_model=list[TestCaseOut])
async def list_tests(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    suite_id: str | None = None,
) -> list[TestCaseOut]:
    stmt = (
        select(TestCase)
        .join(TestSuite, TestCase.suite_id == TestSuite.id)
        .where(TestSuite.owner_id == current_user.id)
    )
    if suite_id:
        stmt = stmt.where(TestCase.suite_id == suite_id)
    result = await db.execute(stmt)
    tests = result.scalars().all()
    return [TestCaseOut.model_validate(t) for t in tests]


@router.get("/tests/{test_id}", response_model=TestCaseOut)
async def get_test(
    test_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TestCaseOut:
    result = await db.execute(
        select(TestCase)
        .join(TestSuite, TestCase.suite_id == TestSuite.id)
        .where(TestCase.id == test_id, TestSuite.owner_id == current_user.id)
    )
    test = result.scalar_one_or_none()
    if not test:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found",
        )
    return TestCaseOut.model_validate(test)


@router.patch("/tests/{test_id}", response_model=TestCaseOut)
async def update_test(
    test_id: str,
    data: TestCaseUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TestCaseOut:
    result = await db.execute(
        select(TestCase)
        .join(TestSuite, TestCase.suite_id == TestSuite.id)
        .where(TestCase.id == test_id, TestSuite.owner_id == current_user.id)
    )
    test = result.scalar_one_or_none()
    if not test:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found",
        )
    if data.name is not None:
        test.name = data.name
    if data.natural_language_spec is not None:
        test.natural_language_spec = data.natural_language_spec
    if data.steps_json is not None:
        test.steps_json = data.steps_json
        test.selectors_version += 1
    await db.commit()
    await db.refresh(test)
    return TestCaseOut.model_validate(test)


@router.post("/tests/{test_id}/generate-steps", response_model=TestCaseOut)
async def generate_steps(
    test_id: str,
    data: GenerateStepsRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> TestCaseOut:
    result = await db.execute(
        select(TestCase, TestSuite)
        .join(TestSuite, TestCase.suite_id == TestSuite.id)
        .where(TestCase.id == test_id, TestSuite.owner_id == current_user.id)
    )
    row = result.one_or_none()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found",
        )
    test, suite = row
    provider = get_provider()
    steps = await provider.generate_steps(data.natural_language_spec, str(suite.base_url))
    test.natural_language_spec = data.natural_language_spec
    test.steps_json = steps
    test.selectors_version += 1
    await db.commit()
    await db.refresh(test)
    return TestCaseOut.model_validate(test)
