from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.schemas.inbox import InboxCreate, InboxResponse
from app.services.inbox_service import add_inbox
from app.services.inbox_service import get_inbox_details, list_inboxes
from app.utils.auth_helpers import check_admin_role
from app.schemas.inbox import InboxUpdate
from app.services.inbox_service import edit_inbox
from app.schemas.inbox import InboxStatusUpdate
from app.services.inbox_service import update_inbox_status
from app.services.inbox_service import generate_widget_snippet
from app.schemas.inbox_agent import InboxAgentCreate, InboxAgentResponse
from app.schemas.agent import AgentResponse
from app.utils.auth_helpers import get_current_user
from app.schemas.pre_chat_field import PreChatFieldCreate, PreChatFieldResponse
from app.services.pre_chat_field_service import add_field
from app.services.pre_chat_field_service import list_fields
from fastapi import Response
from app.schemas.pre_chat_field import PreChatFieldUpdate
from app.services.pre_chat_field_service import edit_field, remove_field


from app.services.inbox_agent_service import (
    assign_agent_to_inbox,
    list_inbox_agents,
    remove_agent_from_inbox,
)

router = APIRouter(prefix="/inboxes", tags=["Inboxes"])


@router.post("", response_model=InboxResponse, status_code=status.HTTP_201_CREATED)
async def create_inbox(
    data: InboxCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await add_inbox(data, db)


@router.get("", response_model=list[InboxResponse])
async def get_inboxes(
    db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    return await list_inboxes(user, db)


@router.get("/{inbox_id}", response_model=InboxResponse, status_code=status.HTTP_200_OK)
async def get_inbox(
    inbox_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await get_inbox_details(inbox_id, db)


@router.patch(
    "/{inbox_id}", response_model=InboxResponse, status_code=status.HTTP_200_OK
)
async def update_inbox(
    inbox_id: UUID,
    data: InboxUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await edit_inbox(inbox_id, data, db)


@router.patch(
    "/{inbox_id}/status", response_model=InboxResponse, status_code=status.HTTP_200_OK
)
async def change_inbox_status(
    inbox_id: UUID,
    data: InboxStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await update_inbox_status(inbox_id, data.is_active, db)


@router.get("/{inbox_id}/snippet")
async def get_widget_snippet(
    inbox_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await generate_widget_snippet(inbox_id, db)


@router.get("/{inbox_id}/agents", response_model=list[AgentResponse])
async def get_inbox_agents(
    inbox_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await list_inbox_agents(inbox_id, db)


@router.post(
    "/{inbox_id}/agents",
    response_model=InboxAgentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def assign_agent(
    inbox_id: UUID,
    data: InboxAgentCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await assign_agent_to_inbox(inbox_id, data, db)


@router.delete("/{inbox_id}/agents/{agent_id}", status_code=status.HTTP_200_OK)
async def remove_inbox_agent(
    inbox_id: UUID,
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    await remove_agent_from_inbox(inbox_id, agent_id, db)


@router.post(
    "/{inbox_id}/fields",
    response_model=PreChatFieldResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_pre_chat_field(
    inbox_id: UUID,
    data: PreChatFieldCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await add_field(inbox_id, data, db)


@router.get("/{inbox_id}/fields", response_model=list[PreChatFieldResponse])
async def get_pre_chat_fields(
    inbox_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await list_fields(inbox_id, db)


@router.patch("/{inbox_id}/fields/{field_id}", response_model=PreChatFieldResponse)
async def update_pre_chat_field(
    inbox_id: UUID,
    field_id: UUID,
    data: PreChatFieldUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await edit_field(inbox_id, field_id, data, db)


@router.delete("/{inbox_id}/fields/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pre_chat_field(
    inbox_id: UUID,
    field_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    await remove_field(inbox_id, field_id, db)

    return Response(status_code=status.HTTP_204_NO_CONTENT)
