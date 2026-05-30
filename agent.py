import asyncio
import json
import os
import re
import sys
import httpx
import websockets

# Fix Windows console encoding for non-ASCII characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

API_TOKEN = os.environ.get("API_BEARER_TOKEN", "")
API_BASE = os.environ.get("API_BASE_URL", "http://localhost:8000/api/v1")
_ws_host = os.environ.get("WS_HOST", "localhost:8000")
WS_URL = f"ws://{_ws_host}/ws/agent?token={API_TOKEN}"

REPLY_TEMPLATES = {
    "zh": "感谢您的消息！我已收到，会尽快回复您。",
    "en": "Thank you for your message! I have received it and will get back to you soon.",
    "ja": "メッセージをありがとうございます！確認しました。できるだけ早くお返事いたします。",
    "ko": "메시지 감사합니다! 확인했으며 가능한 빨리 답변 드리겠습니다.",
    "es": "¡Gracias por su mensaje! Lo he recibido y le responderé lo antes posible.",
    "fr": "Merci pour votre message ! Je l'ai bien reçu et vous répondrai dès que possible.",
}


def detect_language(text: str) -> str:
    # Count CJK characters
    cjk_count = sum(1 for c in text if '一' <= c <= '鿿')
    if cjk_count > 0 and cjk_count / max(len(text), 1) > 0.1:
        return "zh"
    if re.search(r'[぀-ゟ゠-ヿ]', text):
        return "ja"
    if re.search(r'[가-힯]', text):
        return "ko"
    spanish_words = {'hola', 'gracias', 'buenos', 'dias', 'como', 'estas', 'bien', 'por', 'favor'}
    french_words = {'bonjour', 'merci', 'salut', 'oui', 'je', 'suis', 'vous', 'les'}
    lower = set(text.lower().split())
    if lower & spanish_words:
        return "es"
    if lower & french_words:
        return "fr"
    return "en"


async def send_reply(to: str, text: str):
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{API_BASE}/messages/send",
            json={"to": to, "text": text},
            headers={"Authorization": f"Bearer {API_TOKEN}"},
        )
        result = resp.json()
        print(f"  -> Reply sent: {result.get('status', 'unknown')}")
        return result


async def run_agent():
    print(f"Connecting to ws://{_ws_host}/ws/agent ...")
    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                welcome = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
                print(f"Connected! {welcome}")

                while True:
                    raw = await asyncio.wait_for(ws.recv(), timeout=60)
                    msg = json.loads(raw)
                    event = msg.get("event")

                    if event == "ping":
                        await ws.send(json.dumps({"event": "pong"}))
                        continue

                    if event == "new_message":
                        content = msg.get("content", "")
                        phone = msg.get("contact_phone", "")
                        name = msg.get("contact_name") or phone
                        lang = detect_language(content)
                        reply = REPLY_TEMPLATES.get(lang, REPLY_TEMPLATES["en"])

                        print(f"[{lang.upper()}] New message from {name}")
                        await send_reply(phone, reply)

        except (websockets.ConnectionClosed, ConnectionRefusedError, OSError) as e:
            print(f"Connection lost ({e}), reconnecting in 5s...")
            await asyncio.sleep(5)
        except asyncio.TimeoutError:
            print("Timeout, reconnecting...")
            continue
        except Exception as e:
            print(f"Error: {e}, reconnecting in 5s...")
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(run_agent())
