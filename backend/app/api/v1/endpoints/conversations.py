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
    get_pre_chat_answers,
    list_staff_conversations,
    transfer_conversation,
    update_conversation_status,
)
from app.schemas.message import MessageResponse
from app.services.message_service import get_message_history
from app.schemas.transfer import ConversationTransfer
from app.repositories.user_repository import get_transfer_targets
from app.utils.conversation_helpers import check_staff_conversation_access
from app.schemas.conversation_activity import ConversationActivityResponse
from app.services.conversation_activity_service import get_activity_history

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


@router.get("/{conversation_id}/pre-chat-answers")
async def pre_chat_answers(
    conversation_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict[str, str]]:
    return await get_pre_chat_answers(conversation_id, user, db)


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_staff_messages(
    conversation_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_message_history(conversation_id, user, db)


@router.get("/{conversation_id}/transfer-targets")
async def transfer_targets(
    conversation_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conversation = await check_staff_conversation_access(conversation_id, user, db)
    return await get_transfer_targets(conversation.inbox_id, db)


@router.post("/{conversation_id}/transfer", response_model=ConversationResponse)
async def transfer(
    conversation_id: UUID,
    data: ConversationTransfer,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await transfer_conversation(conversation_id, data, user, db)


@router.get("/{conversation_id}/activities", response_model=list[ConversationActivityResponse])
async def get_activities(
    conversation_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_activity_history(conversation_id, user, db)
