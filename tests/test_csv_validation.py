import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.fixture
async def test_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.mark.asyncio
async def test_csv_validation_success(test_client):
    file_bytes = b"name,address,phone\nA,B,1234567890"
    files = {"file": ("test.csv", file_bytes, "text/csv")}
    response = await test_client.post("/hospitals/bulk/validate", files=files)
    assert response.status_code == 200
    assert response.json()["valid"] is True


@pytest.mark.asyncio
async def test_csv_validation_missing_columns(test_client):
    file_bytes = b"wrong1,wrong2\nA,B"
    files = {"file": ("bad.csv", file_bytes, "text/csv")}
    response = await test_client.post("/hospitals/bulk/validate", files=files)
    assert response.status_code == 400
    assert "CSV must include:" in response.json()["detail"]

@pytest.mark.asyncio
async def test_csv_validation_invalid_format(test_client):
    file_bytes = b"\xff\xfe\x00\x00" 
    files = {"file": ("corrupted.csv", file_bytes, "text/csv")}
    response = await test_client.post("/hospitals/bulk/validate", files=files)
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_csv_validation_invalid_mime_type(test_client):
    files = {"file": ("not_csv.txt", b"abc,def", "text/plain")}
    response = await test_client.post("/hospitals/bulk/validate", files=files)
    assert response.status_code == 400
    assert "CSV must include" in response.json()["detail"]
