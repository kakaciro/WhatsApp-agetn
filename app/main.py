import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse

from app.models.base import engine, Base
from app.ws.manager import manager
from app.config import get_settings
from app.api.deps import get_current_token

from app.api.webhooks.incoming import router as webhook_router
from app.api.v1.messages import router as messages_router
from app.api.v1.contacts import router as contacts_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.outreach import router as outreach_router
from app.api.v1.health import router as baileys_router

logger = logging.getLogger(__name__)


async def _authenticate_ws(token: str | None) -> bool:
    if not token:
        return False
    return token == get_settings().api_bearer_token


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.api_bearer_token == "change-me-to-a-secure-token":
        logger.warning(
            "API_BEARER_TOKEN is still the default value. "
            "Set a strong, unique token via the API_BEARER_TOKEN env var."
        )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    for conn in list(manager._connections):
        try:
            await conn.ws.close(code=1001, reason="Server shutting down")
        except Exception:
            pass
    manager._connections.clear()
    await engine.dispose()


_settings = get_settings()

app = FastAPI(
    title="WhatsApp Monitor API",
    description="WhatsApp Auto-Monitor and Reply System - Agent API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if _settings.debug else None,
    redoc_url="/redoc" if _settings.debug else None,
    openapi_url="/openapi.json" if _settings.debug else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(webhook_router)
app.include_router(messages_router, prefix="/api/v1")
app.include_router(contacts_router, prefix="/api/v1")
app.include_router(conversations_router, prefix="/api/v1")
app.include_router(outreach_router, prefix="/api/v1")
app.include_router(baileys_router, prefix="/api/v1")


@app.get("/health", tags=["system"])
async def health_check():
    return {"status": "ok"}


@app.get("/dashboard", response_class=HTMLResponse, tags=["system"])
async def dashboard():
    import os
    html_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    return FileResponse(html_path, media_type="text/html")


@app.websocket("/ws/agent")
async def agent_websocket(ws: WebSocket, token: str | None = Query(None)):
    if not await _authenticate_ws(token):
        await ws.close(code=4001, reason="Unauthorized")
        return

    conn = await manager.connect(ws, agent_id=token[:8] if token else None)
    try:
        await ws.send_json({
            "event": "connected",
            "active_agents": manager.active_count,
        })
        while True:
            data = await ws.receive_json()
            event_type = data.get("event")
            if event_type == "ping":
                await ws.send_json({"event": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(conn)


QR_PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>WhatsApp Login - Scan QR Code</title>
<script src="https://cdn.jsdelivr.net/npm/qrcode@1/build/qrcode.min.js"></script>
<style>
  body { font-family: system-ui; display: flex; justify-content: center; align-items: center;
         min-height: 100vh; margin: 0; background: #111b21; color: #e9edef; flex-direction: column; }
  .container { text-align: center; padding: 40px; background: #1f2c34; border-radius: 16px;
               box-shadow: 0 4px 24px rgba(0,0,0,0.4); }
  h1 { margin-bottom: 8px; font-size: 24px; }
  p { color: #8696a0; margin-bottom: 24px; }
  #qr { background: white; padding: 16px; border-radius: 12px; display: inline-block; min-width: 280px; min-height: 280px; }
  #status { margin-top: 20px; padding: 10px 20px; border-radius: 8px; font-size: 14px; }
  .waiting { background: #2a3942; color: #00a884; }
  .connected { background: #00a884; color: white; }
  .disconnected { background: #3b1b1b; color: #ea4335; }
  .spinner { display: inline-block; width: 20px; height: 20px; border: 3px solid #8696a0;
             border-top: 3px solid #00a884; border-radius: 50%; animation: spin 1s linear infinite; }
  @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
  .steps { text-align: left; margin: 20px auto; max-width: 300px; }
  .steps li { margin: 8px 0; color: #8696a0; }
</style>
</head>
<body>
<div class="container">
  <h1>WhatsApp Login</h1>
  <p>Scan the QR code with WhatsApp to connect</p>
  <div id="qr"><div class="spinner"></div></div>
  <div id="status" class="waiting"><span class="spinner"></span> Waiting for QR code...</div>
  <ol class="steps">
    <li>Open WhatsApp on your phone</li>
    <li>Go to Settings &gt; Linked Devices</li>
    <li>Tap "Link a Device"</li>
    <li>Point your camera at this QR code</li>
  </ol>
</div>
<script>
let lastQr = null;
async function checkStatus() {
  try {
    const resp = await fetch('/api/v1/baileys/status');
    const data = await resp.json();
    const statusEl = document.getElementById('status');
    const qrEl = document.getElementById('qr');

    if (data.state === 'connected') {
      statusEl.className = 'connected';
      statusEl.innerHTML = 'Connected to WhatsApp!';
      qrEl.innerHTML = '<p style="color:#00a884;font-size:48px;margin:40px">&#10003;</p>';
      return;
    }

    if (data.qr && data.qr !== lastQr) {
      lastQr = data.qr;
      qrEl.innerHTML = '';
      const canvas = document.createElement('canvas');
      qrEl.appendChild(canvas);
      QRCode.toCanvas(canvas, data.qr, { width: 280, margin: 2 }, function(err) {
        if (err) console.error(err);
      });
      statusEl.className = 'waiting';
      statusEl.innerHTML = '<span class="spinner"></span> Scan with WhatsApp';
    }

    if (!data.qr && data.state !== 'connected') {
      statusEl.className = 'waiting';
      statusEl.innerHTML = '<span class="spinner"></span> Connecting...';
    }
  } catch(e) {}
}
setInterval(checkStatus, 2000);
checkStatus();
</script>
</body>
</html>"""


@app.get("/login", response_class=HTMLResponse, tags=["system"])
async def login_page(_token: str = Depends(get_current_token)):
    return QR_PAGE
