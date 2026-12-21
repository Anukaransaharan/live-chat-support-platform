from fastapi import APIRouter, Depends, HTTPException

from app.models.user import User, UserRole
from app.utils.auth_helpers import get_current_user
from app.schemas.presence import PresenceUpdate, PresenceResponse
from app.services.presence_service import get_agent_presence, set_agent_presence
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.presence import PresenceStatus

router = APIRouter(prefix="/presence", tags=["Presence"])


@router.get("/me", response_model=PresenceResponse)
async def get_my_presence(user: User = Depends(get_current_user)):
    if user.role != UserRole.AGENT:
        raise HTTPException(403, "Only agents can access presence")

    status = await get_agent_presence(user.id)

    return PresenceResponse(user_id=user.id, status=status)


@router.patch("/me", response_model=PresenceResponse)
async def update_my_presence(
    data: PresenceUpdate, user: User = Depends(get_current_user)
):
    if user.role != UserRole.AGENT:
        raise HTTPException(403, "Only agents can update presence")

    status = await set_agent_presence(user.id, data.status)

    return PresenceResponse(user_id=user.id, status=status)
