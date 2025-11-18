import pytest
import respx
from httpx import AsyncClient, ASGITransport, Response
from app.main import app
@pytest.mark.asyncio
@respx.mock
async def test_batch_activation_failure():
    respx.post("https://hospital-directory.onrender.com/hospitals/").mock(
        return_value=Response(200, json={"id": 101})
    )
    respx.patch("https://hospital-directory.onrender.com/hospitals/batch/").mock(
        return_value=Response(500, json={"detail": "Activation error"})
    )
    csv_content = b"name,address,phone\nHospital A,Address A,12345\n"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/hospitals/bulk",
            files={"file": ("test.csv", csv_content, "text/csv")}
        )
    data = resp.json()
    assert resp.status_code == 200
    assert data["batch_activated"] is False
