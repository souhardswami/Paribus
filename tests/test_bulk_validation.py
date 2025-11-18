import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_bulk_missing_fields():
    csv_content = b"name,address\n ,Address A\nHospital B,\n"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/hospitals/bulk",
            files={"file": ("invalid.csv", csv_content, "text/csv")}
        )
    data = resp.json()
    assert resp.status_code == 200
    assert data["failed_hospitals"] == 2
    assert "Missing required fields" in data["hospitals"][0]["error"]
