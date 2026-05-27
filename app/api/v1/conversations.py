import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, get_current_token
from app.schemas.conversation import ConversationOut, ConversationDetailOut, ConversationContextUpdate
from app.schemas.message import MessageOut
from app.services.conversation_service import (
    list_conversations, get_conversation, get_conversation_messages, update_context,
)

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
async def list_all_conversations(
    contact_id: uuid.UUID | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    convs, _ = await list_conversations(db, contact_id=contact_id, status=status, limit=limit, offset=offset)
    return [ConversationOut.from_orm_conv(c) for c in convs]


@router.get("/{conversation_id}", response_model=ConversationDetailOut)
async def get_single_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    conv = await get_conversation(db, conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages, _ = await get_conversation_messages(db, conversation_id, limit=200)
    return ConversationDetailOut(
        **ConversationOut.from_orm_conv(conv).model_dump(),
        recent_messages=[MessageOut.model_validate(m) for m in messages],
    )


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(
    conversation_id: uuid.UUID,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    messages, _ = await get_conversation_messages(db, conversation_id, limit=limit, offset=offset)
    return [MessageOut.model_validate(m) for m in messages]


@router.post("/{conversation_id}/context", response_model=ConversationOut)
async def set_context(
    conversation_id: uuid.UUID,
    data: ConversationContextUpdate,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    conv = await update_context(db, conversation_id, data)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationOut.from_orm_conv(conv)
