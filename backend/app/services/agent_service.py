from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from app.models.user import User, UserRole
from app.schemas.agent import AgentCreate, AgentUpdate
from app.core.security import hash_password
from app.repositories.user_repository import (
    get_by_email,
    create_user,
    delete_user,
    get_by_id,
    get_all_agents
)


async def create_agent(data: AgentCreate, db: AsyncSession) -> User:

    existing_user = await get_by_email(data.email, db)

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
        )

    password_hash = await run_in_threadpool(
        hash_password, data.password
    )

    agent = User(
        name=data.name,
        email=data.email.strip().lower(),
        password_hash=password_hash,
        role=UserRole.AGENT,
        is_active=True,
        all_inbox_access=data.all_inbox_access,
        max_open_chats=data.max_open_chats
    )

    try:
        agent = await create_user(agent, db)
        await db.commit()

    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to create agent due to a data conflict"
        )

    return agent


async def commit_agent_changes(db: AsyncSession) -> None:
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to save agent changes due to a data conflict"
        )


async def update_agent(agent_id: UUID, data: AgentUpdate, db: AsyncSession) -> User:
    agent = await get_agent_details(agent_id, db)

    if data.email is not None:
        existing_user = await get_by_email(data.email, db)
        if existing_user and existing_user.id != agent.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already exists"
            )
        agent.email = data.email.strip().lower()

    if data.name is not None:
        agent.name = data.name
    if data.all_inbox_access is not None:
        agent.all_inbox_access = data.all_inbox_access
    if data.max_open_chats is not None:
        agent.max_open_chats = data.max_open_chats

    await commit_agent_changes(db)
    return agent


async def update_agent_status(agent_id: UUID, is_active: bool, db: AsyncSession) -> User:
    agent = await get_agent_details(agent_id, db)
    agent.is_active = is_active
    await commit_agent_changes(db)
    return agent


async def delete_agent(agent_id: UUID, db: AsyncSession) -> None:
    agent = await get_agent_details(agent_id, db)
    await delete_user(agent, db)
    await commit_agent_changes(db)


async def list_agents(db: AsyncSession) -> list[User]:

    return await get_all_agents(db)


async def get_agent_details(
    agent_id: UUID, db: AsyncSession
) -> User:

    agent = await get_by_id(agent_id, db)

    if not agent or agent.role != UserRole.AGENT:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    return agent
