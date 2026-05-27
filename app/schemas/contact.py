import uuid
from datetime import datetime
from pydantic import BaseModel, Field


class ContactCreate(BaseModel):
    phone_number: str
    name: str | None = None
    email: str | None = None
    tags: list[str] = Field(default_factory=list)
    custom_fields: dict = Field(default_factory=dict)


class ContactBulkCreate(BaseModel):
    contacts: list[ContactCreate]


class ContactUpdate(BaseModel):
    name: str | None = None
    email: str | None = None
    tags: list[str] | None = None
    custom_fields: dict | None = None


class ContactOut(BaseModel):
    id: uuid.UUID
    phone_number: str
    name: str | None
    email: str | None
    tags: list[str]
    custom_fields: dict
    opt_out: bool
    last_contacted_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}
