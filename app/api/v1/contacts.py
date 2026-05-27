import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, get_current_token
from app.schemas.contact import ContactCreate, ContactBulkCreate, ContactUpdate, ContactOut
from app.services.contact_service import (
    create_contact, create_contacts_bulk, get_contact,
    list_contacts, update_contact, delete_contact, opt_out_contact,
)

router = APIRouter(prefix="/contacts", tags=["contacts"])


@router.get("", response_model=list[ContactOut])
async def list_all_contacts(
    search: str | None = Query(None),
    tag: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    contacts, _ = await list_contacts(db, search=search, tag=tag, limit=limit, offset=offset)
    return [ContactOut.model_validate(c) for c in contacts]


@router.post("", response_model=ContactOut)
async def create_new_contact(
    data: ContactCreate,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    contact = await create_contact(db, data)
    return ContactOut.model_validate(contact)


@router.post("/bulk", response_model=list[ContactOut])
async def bulk_create_contacts(
    data: ContactBulkCreate,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    contacts = await create_contacts_bulk(db, data.contacts)
    return [ContactOut.model_validate(c) for c in contacts]


@router.get("/{contact_id}", response_model=ContactOut)
async def get_single_contact(
    contact_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    contact = await get_contact(db, contact_id)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return ContactOut.model_validate(contact)


@router.put("/{contact_id}", response_model=ContactOut)
async def update_existing_contact(
    contact_id: uuid.UUID,
    data: ContactUpdate,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    contact = await update_contact(db, contact_id, data)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return ContactOut.model_validate(contact)


@router.delete("/{contact_id}")
async def delete_existing_contact(
    contact_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    success = await delete_contact(db, contact_id)
    if not success:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"status": "ok"}


@router.post("/{contact_id}/opt-out")
async def opt_out_existing_contact(
    contact_id: uuid.UUID,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    success = await opt_out_contact(db, contact_id)
    if not success:
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"status": "ok"}
