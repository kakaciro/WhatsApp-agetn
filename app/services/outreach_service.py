import uuid
from datetime import datetime
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.models.message import Message
from app.models.conversation import Conversation
from app.adapters.baileys_bridge import adapter
from app.schemas.outreach import OutreachStats


async def send_outreach_batch(
    db: AsyncSession,
    contact_ids: list[uuid.UUID],
    message_template: str,
    variables: dict[str, dict[str, str]],
    campaign_tag: str,
    delay_ms: int,
    respect_opt_out: bool,
) -> dict:
    results = {"total": len(contact_ids), "sent": 0, "failed": 0, "skipped": 0}

    for contact_id in contact_ids:
        result = await db.execute(select(Contact).where(Contact.id == contact_id))
        contact = result.scalar_one_or_none()
        if not contact:
            results["skipped"] += 1
            continue
        if respect_opt_out and contact.opt_out:
            results["skipped"] += 1
            continue

        contact_vars = variables.get(str(contact_id), {})
        contact_vars.setdefault("name", contact.name or "")
        text = message_template
        for key, value in contact_vars.items():
            text = text.replace(f"{{{{{key}}}}}", value)

        send_result = await adapter.send_text(contact.phone_number, text)

        conv_result = await db.execute(
            select(Conversation)
            .where(Conversation.contact_id == contact.id, Conversation.status == "active")
            .limit(1)
        )
        conversation = conv_result.scalar_one_or_none()
        if not conversation:
            conversation = Conversation(contact_id=contact.id, status="active")
            db.add(conversation)
            await db.flush()

        msg = Message(
            conversation_id=conversation.id,
            direction="outbound",
            sender_type="agent",
            message_type="text",
            content=text,
            status="sent" if send_result.success else "failed",
            error_message=send_result.error,
            external_message_id=send_result.message_id,
            metadata_={"campaign_tag": campaign_tag},
            sent_at=datetime.utcnow() if send_result.success else None,
        )
        db.add(msg)
        contact.last_contacted_at = datetime.utcnow()
        conversation.last_message_at = datetime.utcnow()

        if send_result.success:
            results["sent"] += 1
        else:
            results["failed"] += 1

        await db.flush()

    return results


async def get_campaign_stats(db: AsyncSession, campaign_tag: str) -> OutreachStats:
    result = await db.execute(select(Message))
    all_messages = result.scalars().all()

    campaign_msgs = [
        m for m in all_messages
        if isinstance(m.metadata_, dict) and m.metadata_.get("campaign_tag") == campaign_tag
    ]

    total = len(campaign_msgs)
    sent = sum(1 for m in campaign_msgs if m.status == "sent")
    delivered = sum(1 for m in campaign_msgs if m.status == "delivered")
    failed = sum(1 for m in campaign_msgs if m.status == "failed")

    return OutreachStats(
        campaign_tag=campaign_tag,
        total=total,
        sent=sent,
        delivered=delivered,
        failed=failed,
        pending=total - sent - delivered - failed,
    )
