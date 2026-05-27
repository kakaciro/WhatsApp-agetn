import uuid
from pydantic import BaseModel, Field


class OutreachSend(BaseModel):
    contact_ids: list[uuid.UUID]
    message_template: str
    variables: dict[str, dict[str, str]] = Field(default_factory=dict)
    campaign_tag: str = ""
    delay_ms: int = 5000
    respect_opt_out: bool = True


class OutreachStats(BaseModel):
    campaign_tag: str
    total: int
    sent: int
    delivered: int
    failed: int
    pending: int
