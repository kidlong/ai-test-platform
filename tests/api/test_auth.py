import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login():
    from app.main import app
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Register
        res = await client.post("/auth/register", json={"email": "test@example.com", "password": "secret123"})
        assert res.status_code == 201
        user = res.json()
        assert user["email"] == "test@example.com"

        # Login
        res = await client.post("/auth/login", json={"email": "test@example.com", "password": "secret123"})
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        assert "refresh_token" in data
