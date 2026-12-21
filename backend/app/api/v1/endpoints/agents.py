from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User
from app.schemas.inbox import InboxResponse
from app.services.inbox_agent_service import list_agent_inboxes
from app.schemas.agent import AgentCreate, AgentResponse, AgentStatusUpdate, AgentUpdate
from app.services.agent_service import (
    create_agent,
    delete_agent,
    get_agent_details,
    list_agents,
    update_agent,
    update_agent_status,
)
from app.utils.auth_helpers import check_admin_role

router = APIRouter(prefix="/agents", tags=["Agents"])


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def add_agent(
    data: AgentCreate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await create_agent(data, db)


@router.get("", response_model=list[AgentResponse], status_code=status.HTTP_200_OK)
async def get_agents(
    db: AsyncSession = Depends(get_db), admin: User = Depends(check_admin_role)
):
    return await list_agents(db)


@router.get("/{agent_id}", response_model=AgentResponse, status_code=status.HTTP_200_OK)
async def get_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await get_agent_details(agent_id, db)


@router.get("/{agent_id}/inboxes", response_model=list[InboxResponse])
async def get_agent_inboxes(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await list_agent_inboxes(agent_id, db)


@router.patch("/{agent_id}", response_model=AgentResponse)
async def edit_agent(
    agent_id: UUID,
    data: AgentUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await update_agent(agent_id, data, db)


@router.patch("/{agent_id}/status", response_model=AgentResponse)
async def change_agent_status(
    agent_id: UUID,
    data: AgentStatusUpdate,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    return await update_agent_status(agent_id, data.is_active, db)


@router.delete("/{agent_id}", status_code=status.HTTP_200_OK)
async def remove_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(check_admin_role),
):
    await delete_agent(agent_id, db)
