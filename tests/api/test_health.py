import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_healthz():
    from app.main import app
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_readyz():
    from app.main import app
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/readyz")
    assert response.status_code == 200
    assert "database" in response.json()
