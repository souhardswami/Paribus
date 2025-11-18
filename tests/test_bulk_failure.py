import pytest
import respx
from httpx import AsyncClient, ASGITransport, Response
from app.main import app


@pytest.mark.asyncio
@respx.mock
async def test_bulk_external_api_failure():
    respx.post("https://hospital-directory.onrender.com/hospitals/").mock(
        return_value=Response(500, json={"detail": "Server error"})
    )
    respx.patch("https://hospital-directory.onrender.com/hospitals/batch/").mock(
        return_value=Response(200, json={"activated": True})
    )
    csv_content = b"name,address,phone\nHospital A,Address A,12345\n"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/hospitals/bulk",
            files={"file": ("fail.csv", csv_content, "text/csv")}
        )
    data = resp.json()
    assert resp.status_code == 200
    assert data["failed_hospitals"] == 1
    assert "Server error" in data["hospitals"][0]["error"]
