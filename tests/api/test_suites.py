import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_and_list_suites():
    from app.main import app
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Register and login
        await client.post("/auth/register", json={"email": "suite@test.com", "password": "secret123"})
        login = await client.post("/auth/login", json={"email": "suite@test.com", "password": "secret123"})
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create suite
        res = await client.post("/suites", json={"name": "My Suite", "description": "Test suite", "base_url": "https://example.com"}, headers=headers)
        assert res.status_code == 200
        suite = res.json()
        assert suite["name"] == "My Suite"

        # List suites
        res = await client.get("/suites", headers=headers)
        assert res.status_code == 200
        assert len(res.json()) >= 1
