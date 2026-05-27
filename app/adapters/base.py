from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SendMessageResult:
    success: bool
    message_id: str | None = None
    error: str | None = None


@dataclass
class ReceivedMessage:
    external_message_id: str
    from_number: str
    timestamp: int
    message_type: str
    content: str
    media_url: str | None = None


class WhatsAppAdapter(ABC):
    @abstractmethod
    async def send_text(self, to: str, text: str) -> SendMessageResult: ...

    @abstractmethod
    async def health_check(self) -> bool: ...
