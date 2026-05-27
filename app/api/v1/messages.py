import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, get_current_token
from app.schemas.message import MessageSend, MessageOut, MessageListOut
from app.services.message_service import send_message, get_unread_messages, list_messages

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("/unread", response_model=MessageListOut)
async def unread_messages(
    since: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    messages = await get_unread_messages(db, since=since, limit=limit)
    return MessageListOut(
        items=[MessageOut.model_validate(m) for m in messages],
        total=len(messages),
    )


@router.get("", response_model=MessageListOut)
async def list_all_messages(
    conversation_id: uuid.UUID | None = Query(None),
    direction: str | None = Query(None),
    since: datetime | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    messages, total = await list_messages(
        db, conversation_id=conversation_id, direction=direction, since=since, limit=limit, offset=offset,
    )
    return MessageListOut(items=[MessageOut.model_validate(m) for m in messages], total=total)


@router.get("/{message_id}", response_model=MessageOut)
async def get_message(
    message_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    from sqlalchemy import select
    from app.models.message import Message
    result = await db.execute(select(Message).where(Message.id == message_id))
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return MessageOut.model_validate(message)


@router.post("/send", response_model=MessageOut)
async def send_text_message(
    req: MessageSend,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    message = await send_message(db, req)
    return MessageOut.model_validate(message)
