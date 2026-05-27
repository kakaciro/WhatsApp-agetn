import uuid
from sqlalchemy import select, func, or_, String
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.schemas.contact import ContactCreate, ContactUpdate
from app.utils.phone import normalize_phone


async def create_contact(db: AsyncSession, data: ContactCreate) -> Contact:
    phone = normalize_phone(data.phone_number)
    contact = Contact(
        phone_number=phone,
        name=data.name,
        email=data.email,
        tags=data.tags,
        custom_fields=data.custom_fields,
    )
    db.add(contact)
    await db.flush()
    return contact


async def create_contacts_bulk(db: AsyncSession, contacts_data: list[ContactCreate]) -> list[Contact]:
    contacts = []
    for data in contacts_data:
        phone = normalize_phone(data.phone_number)
        existing = await db.execute(select(Contact).where(Contact.phone_number == phone))
        contact = existing.scalar_one_or_none()
        if contact:
            if data.name and not contact.name:
                contact.name = data.name
            if data.tags:
                existing_tags = set(contact.tags or [])
                existing_tags.update(data.tags)
                contact.tags = list(existing_tags)
            if data.custom_fields:
                merged = dict(contact.custom_fields or {})
                merged.update(data.custom_fields)
                contact.custom_fields = merged
        else:
            contact = Contact(
                phone_number=phone,
                name=data.name,
                email=data.email,
                tags=data.tags,
                custom_fields=data.custom_fields,
            )
            db.add(contact)
        contacts.append(contact)
    await db.flush()
    return contacts


async def get_contact(db: AsyncSession, contact_id: uuid.UUID) -> Contact | None:
    result = await db.execute(select(Contact).where(Contact.id == contact_id))
    return result.scalar_one_or_none()


async def list_contacts(
    db: AsyncSession,
    search: str | None = None,
    tag: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Contact], int]:
    query = select(Contact)
    count_query = select(func.count(Contact.id))

    if search:
        pattern = f"%{search}%"
        filter_cond = or_(Contact.phone_number.ilike(pattern), Contact.name.ilike(pattern))
        query = query.where(filter_cond)
        count_query = count_query.where(filter_cond)

    if tag:
        tag_pattern = f'%"{tag}"%'
        query = query.where(Contact.tags.cast(String).like(tag_pattern))
        count_query = count_query.where(Contact.tags.cast(String).like(tag_pattern))

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = query.order_by(Contact.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def update_contact(db: AsyncSession, contact_id: uuid.UUID, data: ContactUpdate) -> Contact | None:
    contact = await get_contact(db, contact_id)
    if not contact:
        return None
    if data.name is not None:
        contact.name = data.name
    if data.email is not None:
        contact.email = data.email
    if data.tags is not None:
        contact.tags = data.tags
    if data.custom_fields is not None:
        merged = dict(contact.custom_fields or {})
        merged.update(data.custom_fields)
        contact.custom_fields = merged
    await db.flush()
    return contact


async def delete_contact(db: AsyncSession, contact_id: uuid.UUID) -> bool:
    contact = await get_contact(db, contact_id)
    if not contact:
        return False
    await db.delete(contact)
    await db.flush()
    return True


async def opt_out_contact(db: AsyncSession, contact_id: uuid.UUID) -> bool:
    contact = await get_contact(db, contact_id)
    if not contact:
        return False
    contact.opt_out = True
    await db.flush()
    return True
