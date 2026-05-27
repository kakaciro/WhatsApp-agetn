import httpx
from app.adapters.base import WhatsAppAdapter, SendMessageResult
from app.config import get_settings


class BaileysBridge(WhatsAppAdapter):
    def __init__(self):
        self.base_url = get_settings().baileys_sidecar_url

    async def send_text(self, to: str, text: str) -> SendMessageResult:
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.post(f"{self.base_url}/api/send", json={"to": to, "text": text})
                data = resp.json()
                if resp.status_code == 200 and data.get("success"):
                    return SendMessageResult(success=True, message_id=data.get("messageId"))
                return SendMessageResult(success=False, error=data.get("error", "Unknown error"))
            except httpx.RequestError as e:
                return SendMessageResult(success=False, error=f"Connection error: {e}")

    async def health_check(self) -> bool:
        async with httpx.AsyncClient(timeout=5) as client:
            try:
                resp = await client.get(f"{self.base_url}/health")
                return resp.status_code == 200
            except httpx.RequestError:
                return False

    async def get_status(self) -> dict:
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                resp = await client.get(f"{self.base_url}/api/status")
                return resp.json()
            except httpx.RequestError:
                return {"state": "disconnected", "qr": None}

    async def reconnect(self) -> bool:
        async with httpx.AsyncClient(timeout=30) as client:
            try:
                resp = await client.post(f"{self.base_url}/api/reconnect")
                return resp.status_code == 200
            except httpx.RequestError:
                return False


adapter = BaileysBridge()
