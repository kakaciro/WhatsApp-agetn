import hmac
import hashlib

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session
from app.config import get_settings
from app.schemas.message import IncomingMessage, StatusUpdate, AgentNotification
from app.services.webhook_processor import process_incoming
from app.models.message import Message
from app.models.conversation import Conversation
from app.ws.manager import manager

router = APIRouter(prefix="/webhook", tags=["webhooks"])


def _verify_webhook_secret(x_webhook_secret: str | None = Header(None)) -> None:
    expected = get_settings().webhook_secret
    if not expected:
        return
    if not x_webhook_secret or not hmac.compare_digest(x_webhook_secret, expected):
        raise HTTPException(status_code=401, detail="Invalid webhook secret")


@router.post("/incoming")
async def receive_incoming(
    msg: IncomingMessage,
    db: AsyncSession = Depends(get_db_session),
    _secret: None = Depends(_verify_webhook_secret),
):
    message = await process_incoming(db, msg)

    if manager.active_count > 0:
        notification = AgentNotification(
            conversation_id=message.conversation_id,
            contact_phone=msg.from_number,
            contact_name=message.conversation.contact.name if message.conversation and message.conversation.contact else None,
            message_id=message.id,
            message_type=message.message_type,
            content=message.content,
            timestamp=message.created_at,
        )
        await manager.broadcast(notification.model_dump(mode="json"))

    return {"status": "ok", "message_id": str(message.id)}


@router.post("/status")
async def receive_status(
    update: StatusUpdate,
    db: AsyncSession = Depends(get_db_session),
    _secret: None = Depends(_verify_webhook_secret),
):
    from sqlalchemy import select
    result = await db.execute(
        select(Message).where(Message.external_message_id == update.message_id)
    )
    message = result.scalar_one_or_none()
    if message:
        message.status = update.status
        from datetime import datetime
        if update.status == "delivered":
            message.delivered_at = datetime.utcnow()
        elif update.status == "read":
            message.read_at = datetime.utcnow()
        await db.flush()
    return {"status": "ok"}
