import pytest
from unittest.mock import AsyncMock


@pytest.mark.asyncio
async def test_heuristic_heal_text_match():
    from runner.self_heal import _heuristic_heal
    page = AsyncMock()
    page.locator.return_value.count.return_value = 1
    result = await _heuristic_heal(page, "Submit")
    assert result == "text=Submit"


@pytest.mark.asyncio
async def test_heuristic_heal_no_match():
    from runner.self_heal import _heuristic_heal
    page = AsyncMock()
    page.locator.return_value.count.side_effect = Exception("not found")
    result = await _heuristic_heal(page, "#nonexistent")
    assert result is None
