import httpx
import asyncio
from app.config import HOSPITAL_API_BASE, REQUEST_TIMEOUT, RETRY_ATTEMPTS, RETRY_BACKOFF_FACTOR

async def _request_with_retries(client: httpx.AsyncClient, method: str, url: str, **kwargs) -> httpx.Response:
    last_exc = None
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            r = await client.request(method, url, timeout=REQUEST_TIMEOUT, **kwargs)
            r.raise_for_status()
            return r
        except (httpx.TransportError, httpx.HTTPStatusError) as e:
            last_exc = e
            status = getattr(e, "response", None)
            code = status.status_code if status is not None else None
            if code and 400 <= code < 500:
                raise
            backoff = RETRY_BACKOFF_FACTOR * (2 ** (attempt - 1))
            await asyncio.sleep(backoff)
    
    raise last_exc

async def create_hospital(client: httpx.AsyncClient, payload: dict) -> dict:
    url = f"{HOSPITAL_API_BASE}/hospitals/"
    resp = await _request_with_retries(client, "POST", url, json=payload)
    return resp.json()

async def activate_batch(client: httpx.AsyncClient, batch_id: str) -> bool:
    url = f"{HOSPITAL_API_BASE}/hospitals/batch/{batch_id}/activate"
    try:
        resp = await _request_with_retries(client, "PATCH", url)
        return True
    except Exception:
        return False
    
async def get_batch_hospitals(client: httpx.AsyncClient, batch_id: str):
    url = f"{HOSPITAL_API_BASE}/hospitals/batch/{batch_id}"
    try:
        resp = await _request_with_retries(client, "GET", url)
        return resp.json()
    except Exception:
        return None
