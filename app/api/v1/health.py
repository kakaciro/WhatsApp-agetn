from fastapi import APIRouter, Depends
from app.adapters.baileys_bridge import adapter
from app.api.deps import get_current_token
from app.ws.manager import manager

router = APIRouter(prefix="/baileys", tags=["baileys"])


@router.get("/status")
async def baileys_status(_token: str = Depends(get_current_token)):
    return await adapter.get_status()


@router.post("/reconnect")
async def baileys_reconnect(_token: str = Depends(get_current_token)):
    success = await adapter.reconnect()
    return {"success": success}


@router.get("/agents/status", tags=["agents"])
async def agents_status(_token: str = Depends(get_current_token)):
    return {"connected_agents": manager.active_count}
