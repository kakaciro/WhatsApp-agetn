import uuid
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.message import Message
from app.schemas.conversation import ConversationContextUpdate


async def list_conversations(
    db: AsyncSession,
    contact_id: uuid.UUID | None = None,
    status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Conversation], int]:
    query = select(Conversation)
    count_query = select(func.count(Conversation.id))

    if contact_id:
        query = query.where(Conversation.contact_id == contact_id)
        count_query = count_query.where(Conversation.contact_id == contact_id)
    if status:
        query = query.where(Conversation.status == status)
        count_query = count_query.where(Conversation.status == status)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = query.order_by(Conversation.last_message_at.desc().nullslast(), Conversation.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def get_conversation(db: AsyncSession, conversation_id: uuid.UUID) -> Conversation | None:
    result = await db.execute(select(Conversation).where(Conversation.id == conversation_id))
    return result.scalar_one_or_none()


async def get_conversation_messages(
    db: AsyncSession,
    conversation_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Message], int]:
    count_query = select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def update_context(db: AsyncSession, conversation_id: uuid.UUID, data: ConversationContextUpdate) -> Conversation | None:
    conv = await get_conversation(db, conversation_id)
    if not conv:
        return None
    conv.context_summary = data.context_summary
    await db.flush()
    return conv
