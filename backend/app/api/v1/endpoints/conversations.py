from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.models.conversation import ConversationStatus
from app.utils.auth_helpers import get_current_user
from app.schemas.conversation import (
    ConversationFilter,
    ConversationResponse,
    ConversationStatusUpdate,
)
from app.services.conversation_service import (
    list_staff_conversations,
    update_conversation_status,
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=list[ConversationResponse])
async def get_conversations(
    scope: ConversationFilter = ConversationFilter.ALL,
    inbox_id: UUID | None = None,
    status: ConversationStatus | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_staff_conversations(user, db, scope, inbox_id, status)


@router.patch("/{conversation_id}/status", response_model=ConversationResponse)
async def change_conversation_status(
    conversation_id: UUID,
    data: ConversationStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await update_conversation_status(conversation_id, data.status, user, db)
