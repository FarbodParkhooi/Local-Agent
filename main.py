import ollama
from ollama import Client, AsyncClient, ResponseError

# Uses OLLAMA_HOST env var if host is omitted; default is http://localhost:11434
client = Client()

# Explicit host + httpx kwargs (timeout, headers, proxy, etc.)
client = Client(
    host="http://localhost:11434",
    timeout=120.0,                       # seconds, or httpx.Timeout(...)
    headers={"X-Trace-Id": "req-123"},   # forwarded to every request
)

async_client = AsyncClient(host="http://localhost:11434", timeout=120.0)