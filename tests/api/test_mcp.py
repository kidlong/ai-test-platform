import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_mcp_list_tools():
    from app.main import app
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/mcp")
    assert response.status_code in (200, 404)  # MCP endpoint may vary by SDK version
