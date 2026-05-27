from fastapi import APIRouter
from app.adapters.baileys_bridge import adapter
from app.ws.manager import manager

router = APIRouter(prefix="/baileys", tags=["baileys"])


@router.get("/status")
async def baileys_status():
    return await adapter.get_status()


@router.post("/reconnect")
async def baileys_reconnect():
    success = await adapter.reconnect()
    return {"success": success}


@router.get("/agents/status", tags=["agents"])
async def agents_status():
    return {"connected_agents": manager.active_count}
