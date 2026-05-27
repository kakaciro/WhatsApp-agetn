import uuid
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.models.conversation import Conversation
from app.models.message import Message
from app.utils.phone import normalize_phone
from app.utils.dedup import is_duplicate
from app.schemas.message import IncomingMessage


async def process_incoming(db: AsyncSession, msg: IncomingMessage) -> Message:
    if await is_duplicate(db, msg.external_message_id):
        result = await db.execute(select(Message).where(Message.external_message_id == msg.external_message_id))
        return result.scalar_one()

    phone = normalize_phone(msg.from_number)

    result = await db.execute(select(Contact).where(Contact.phone_number == phone))
    contact = result.scalar_one_or_none()
    if not contact:
        contact = Contact(phone_number=phone, name=None)
        db.add(contact)
        await db.flush()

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

    now = datetime.utcfromtimestamp(msg.timestamp / 1000) if msg.timestamp > 1e12 else datetime.utcfromtimestamp(msg.timestamp)

    message = Message(
        conversation_id=conversation.id,
        external_message_id=msg.external_message_id,
        direction="inbound",
        sender_type="contact",
        message_type=msg.message_type,
        content=msg.content,
        media_url=msg.media_url,
        status="delivered",
        created_at=now,
    )
    db.add(message)

    conversation.last_message_at = now
    contact.last_contacted_at = now

    await db.flush()
    return message
