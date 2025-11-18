import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_bulk_upload_success():
    csv_content = b"name,address,phone\nHospital A,Address A,12345\nHospital B,Address B,\n"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/hospitals/bulk",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )
    assert response.status_code == 200
    data = response.json()
    assert "batch_id" in data
    assert data["total_hospitals"] == 2
    assert len(data["hospitals"]) == 2
    row1 = data["hospitals"][0]
    row2 = data["hospitals"][1]
    assert row1["phone"] == "12345"
