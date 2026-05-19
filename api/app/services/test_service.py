from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.test_case import TestCase
from app.models.suite import TestSuite
from app.llm import get_provider


class TestService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_test_case(self, suite_id: str, name: str, natural_language_spec: str) -> TestCase:
        suite_result = await self.db.execute(select(TestSuite).where(TestSuite.id == suite_id))
        suite = suite_result.scalar_one_or_none()
        if not suite:
            raise ValueError("Suite not found")
        provider = get_provider()
        steps = await provider.generate_steps(natural_language_spec, str(suite.base_url))
        test = TestCase(suite_id=suite_id, name=name, natural_language_spec=natural_language_spec, steps_json=steps)
        self.db.add(test)
        await self.db.commit()
        await self.db.refresh(test)
        return test
    
    async def update_test_steps(self, test_id: str, steps_json: list[dict[str, Any]]) -> TestCase:
        result = await self.db.execute(select(TestCase).where(TestCase.id == test_id))
        test = result.scalar_one_or_none()
        if not test:
            raise ValueError("Test case not found")
        test.steps_json = steps_json
        test.selectors_version += 1
        await self.db.commit()
        await self.db.refresh(test)
        return test
