import pytest
from unittest.mock import AsyncMock


@pytest.mark.asyncio
async def test_execute_action_navigate():
    from runner.actions import execute_action
    page = AsyncMock()
    step = AsyncMock()
    db = AsyncMock()

    await execute_action(page, {"action": "navigate", "target": {"type": "url", "value": "https://example.com"}}, step, db)
    page.goto.assert_called_once_with("https://example.com", timeout=30000)
