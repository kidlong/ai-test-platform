from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.test_case import TestCase
from app.schemas.test_case import TestCaseCreate, TestCaseUpdate, TestCaseOut, GenerateStepsRequest
from app.services.test_service import TestService

router = APIRouter(prefix="/tests", tags=["tests"])

@router.post("", response_model=TestCaseOut)
async def create_test(data: TestCaseCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = TestService(db)
    test = await service.create_test_case(data.suite_id, data.name, data.natural_language_spec)
    return test

@router.get("", response_model=list[TestCaseOut])
async def list_tests(suite_id: str | None = None, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    query = select(TestCase)
    if suite_id:
        query = query.where(TestCase.suite_id == suite_id)
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/{test_id}", response_model=TestCaseOut)
async def get_test(test_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TestCase).where(TestCase.id == test_id))
    test = result.scalar_one_or_none()
    if not test:
        raise ValueError("Test not found")
    return test

@router.patch("/{test_id}", response_model=TestCaseOut)
async def update_test(test_id: str, data: TestCaseUpdate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TestCase).where(TestCase.id == test_id))
    test = result.scalar_one_or_none()
    if not test:
        raise ValueError("Test not found")
    if data.name is not None:
        test.name = data.name
    if data.natural_language_spec is not None:
        test.natural_language_spec = data.natural_language_spec
    if data.steps_json is not None:
        test.steps_json = data.steps_json
    await db.commit()
    await db.refresh(test)
    return test

@router.post("/{test_id}/generate-steps", response_model=TestCaseOut)
async def generate_steps(test_id: str, data: GenerateStepsRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models.suite import TestSuite
    result = await db.execute(select(TestCase).where(TestCase.id == test_id))
    test = result.scalar_one_or_none()
    if not test:
        raise ValueError("Test not found")
    service = TestService(db)
    test = await service.create_test_case(test.suite_id, test.name, data.natural_language_spec)
    return test
