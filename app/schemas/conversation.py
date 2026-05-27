import uuid
from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.message import MessageOut


class ConversationOut(BaseModel):
    id: uuid.UUID
    contact_id: uuid.UUID
    phone_number: str = ""
    name: str = ""
    status: str
    context_summary: str | None
    last_message_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_conv(cls, conv):
        d = {
            "id": conv.id,
            "contact_id": conv.contact_id,
            "phone_number": conv.contact.phone_number if conv.contact else "",
            "name": (conv.contact.name or "") if conv.contact else "",
            "status": conv.status,
            "context_summary": conv.context_summary,
            "last_message_at": conv.last_message_at,
            "created_at": conv.created_at,
        }
        return cls(**d)


class ConversationDetailOut(ConversationOut):
    recent_messages: list[MessageOut] = Field(default_factory=list)


class ConversationContextUpdate(BaseModel):
    context_summary: str
