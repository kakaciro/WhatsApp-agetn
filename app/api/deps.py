from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.base import get_db

security = HTTPBearer()


async def get_current_token(credentials: HTTPAuthorizationCredentials = Security(security)) -> str:
    settings = get_settings()
    if credentials.credentials != settings.api_bearer_token:
        raise HTTPException(status_code=401, detail="Invalid token")
    return credentials.credentials


async def get_db_session() -> AsyncSession:
    async for session in get_db():
        yield session
