import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class IncomingMessage(BaseModel):
    external_message_id: str
    from_number: str
    timestamp: int
    message_type: str = "text"
    content: str = ""
    media_url: str | None = None


class StatusUpdate(BaseModel):
    message_id: str
    status: str


class MessageSend(BaseModel):
    to: str
    text: str
    conversation_id: uuid.UUID | None = None
    metadata: dict = Field(default_factory=dict)


class MessageOut(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    external_message_id: str | None
    direction: str
    sender_type: str
    message_type: str
    content: str
    status: str
    metadata_: dict = Field(default_factory=dict)
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageListOut(BaseModel):
    items: list[MessageOut]
    total: int


class AgentNotification(BaseModel):
    event: str = "new_message"
    conversation_id: uuid.UUID
    contact_phone: str
    contact_name: str | None = None
    message_id: uuid.UUID
    message_type: str
    content: str
    timestamp: datetime
    metadata: dict = Field(default_factory=dict)
