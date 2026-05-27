from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message


async def is_duplicate(db: AsyncSession, external_message_id: str) -> bool:
    if not external_message_id:
        return False
    result = await db.execute(
        select(Message.id).where(Message.external_message_id == external_message_id).limit(1)
    )
    return result.scalar_one_or_none() is not None
