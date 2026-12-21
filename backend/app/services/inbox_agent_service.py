from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.inbox_agent import InboxAgent
from app.models.inbox import Inbox
from app.repositories.inbox_repository import get_all_inboxes
from app.models.user import User
from app.schemas.inbox_agent import InboxAgentCreate

from app.services.inbox_service import get_inbox_details
from app.services.agent_service import get_agent_details

from app.repositories.inbox_agent_repository import (
    get_inbox_agent,
    create_inbox_agent,
    delete_inbox_agent,
    get_agents_by_inbox,
    get_inboxes_by_agent,
)


async def list_agent_inboxes(agent_id: UUID, db: AsyncSession) -> list[Inbox]:
    agent = await get_agent_details(agent_id, db)
    if agent.all_inbox_access:
        return await get_all_inboxes(db)
    return await get_inboxes_by_agent(agent.id, db)


async def list_inbox_agents(inbox_id: UUID, db: AsyncSession) -> list[User]:
    await get_inbox_details(inbox_id, db)
    return await get_agents_by_inbox(inbox_id, db)


async def assign_agent_to_inbox(
    inbox_id: UUID,
    data: InboxAgentCreate,
    db: AsyncSession
) -> InboxAgent:

    await get_inbox_details(inbox_id, db)

    agent = await get_agent_details(data.user_id, db)

    if not agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent is inactive"
        )

    existing_assignment = await get_inbox_agent(
        inbox_id, data.user_id, db
    )

    if existing_assignment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Agent already assigned to this inbox"
        )

    inbox_agent = InboxAgent(
        inbox_id=inbox_id,
        user_id=data.user_id
    )

    try:
        inbox_agent = await create_inbox_agent(
            inbox_agent, db
        )

        await db.commit()

    except IntegrityError:
        await db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to assign agent due to a data conflict"
        )

    return inbox_agent


async def remove_agent_from_inbox(
    inbox_id: UUID, agent_id: UUID, db: AsyncSession
) -> None:
    if not await delete_inbox_agent(inbox_id, agent_id, db):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inbox assignment not found",
        )
    await db.commit()
