import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_get_batch_result():
    csv = b"name,address\nHospital A,Address A\n"

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post("/hospitals/bulk",
                             files={"file": ("test.csv", csv, "text/csv")})
        batch_id = resp.json()["batch_id"]
        result_resp = await ac.get(f"/hospitals/bulk/{batch_id}")

    assert result_resp.status_code == 200
    data = result_resp.json()
    assert data["batch_id"] == batch_id
