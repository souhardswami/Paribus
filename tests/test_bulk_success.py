import pytest
import respx
from httpx import AsyncClient, ASGITransport, Response
from app.main import app

@pytest.mark.asyncio
@respx.mock
async def test_bulk_upload_success():
    respx.post("https://hospital-directory.onrender.com/hospitals/").mock(
        return_value=Response(200, json={"id": 101})
    )

    respx.patch("https://hospital-directory.onrender.com/hospitals/batch/").mock(
        return_value=Response(200, json={"activated": True})
    )

    csv_content = (
        b"name,address,phone\n"
        b"Hospital A,Address A,12345\n"
        b"Hospital B,Address B,\n"
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/hospitals/bulk",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_hospitals"] == 2
    assert data["failed_hospitals"] == 0
    assert len(data["hospitals"]) == 2
    assert data["hospitals"][0]["phone"] == "12345"
