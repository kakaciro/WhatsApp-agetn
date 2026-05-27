from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db_session, get_current_token
from app.schemas.outreach import OutreachSend, OutreachStats
from app.services.outreach_service import send_outreach_batch, get_campaign_stats

router = APIRouter(prefix="/outreach", tags=["outreach"])


@router.post("/send")
async def send_outreach(
    req: OutreachSend,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    results = await send_outreach_batch(
        db,
        contact_ids=req.contact_ids,
        message_template=req.message_template,
        variables=req.variables,
        campaign_tag=req.campaign_tag,
        delay_ms=req.delay_ms,
        respect_opt_out=req.respect_opt_out,
    )
    return results


@router.get("/campaigns/{campaign_tag}/stats", response_model=OutreachStats)
async def campaign_stats(
    campaign_tag: str,
    db: AsyncSession = Depends(get_db_session),
    _token: str = Depends(get_current_token),
):
    stats = await get_campaign_stats(db, campaign_tag)
    return stats
