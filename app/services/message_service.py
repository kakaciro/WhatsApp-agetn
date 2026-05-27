import uuid
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.models.conversation import Conversation
from app.models.contact import Contact
from app.adapters.baileys_bridge import adapter
from app.utils.phone import normalize_phone
from app.schemas.message import MessageSend


async def send_message(db: AsyncSession, req: MessageSend) -> Message:
    phone = normalize_phone(req.to)

    result = await db.execute(select(Contact).where(Contact.phone_number == phone))
    contact = result.scalar_one_or_none()
    if not contact:
        contact = Contact(phone_number=phone)
        db.add(contact)
        await db.flush()

    if req.conversation_id:
        conv_id = req.conversation_id
    else:
        result = await db.execute(
            select(Conversation)
            .where(Conversation.contact_id == contact.id, Conversation.status == "active")
            .order_by(Conversation.created_at.desc())
            .limit(1)
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            conversation = Conversation(contact_id=contact.id, status="active")
            db.add(conversation)
            await db.flush()
        conv_id = conversation.id

    send_result = await adapter.send_text(phone, req.text)

    msg = Message(
        conversation_id=conv_id,
        direction="outbound",
        sender_type="agent",
        message_type="text",
        content=req.text,
        status="sent" if send_result.success else "failed",
        error_message=send_result.error,
        external_message_id=send_result.message_id,
        metadata_=req.metadata,
        sent_at=datetime.utcnow() if send_result.success else None,
    )
    db.add(msg)

    contact.last_contacted_at = datetime.utcnow()
    await db.flush()
    return msg


async def get_unread_messages(db: AsyncSession, since: datetime | None = None, limit: int = 50) -> list[Message]:
    query = (
        select(Message)
        .where(Message.direction == "inbound")
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    if since:
        query = query.where(Message.created_at > since)
    result = await db.execute(query)
    return list(result.scalars().all())


async def list_messages(
    db: AsyncSession,
    conversation_id: uuid.UUID | None = None,
    direction: str | None = None,
    since: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Message], int]:
    query = select(Message)
    count_query = select(func.count(Message.id))

    if conversation_id:
        query = query.where(Message.conversation_id == conversation_id)
        count_query = count_query.where(Message.conversation_id == conversation_id)
    if direction:
        query = query.where(Message.direction == direction)
        count_query = count_query.where(Message.direction == direction)
    if since:
        query = query.where(Message.created_at > since)
        count_query = count_query.where(Message.created_at > since)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = query.order_by(Message.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all()), total
