import httpx
from app.config import CONCURRENT_WORKERS

client_limits = httpx.Limits(
    max_keepalive_connections=CONCURRENT_WORKERS,
    max_connections=CONCURRENT_WORKERS * 2
)

async_client = httpx.AsyncClient(limits=client_limits)
