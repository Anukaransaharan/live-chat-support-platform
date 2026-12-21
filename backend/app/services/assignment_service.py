from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user_repository import get_agents_for_inbox
from app.services.presence_service import get_agent_presence
from app.schemas.presence import PresenceStatus
from app.repositories.conversation_repository import count_agent_open_conversations
from app.core.redis import redis_client

from app.repositories.conversation_repository import assign_if_waiting, get_unassigned_conversations
from app.models.conversation_activity import ActivityEventType
from app.services.conversation_activity_service import record_activity
from app.repositories.inbox_repository import get_by_id as get_inbox_by_id


async def get_online_agents_for_inbox(inbox_id: UUID, db: AsyncSession) -> list[User]:

    agents = await get_agents_for_inbox(inbox_id, db)

    online_agents = []

    for agent in agents:
        status = await get_agent_presence(agent.id)

        if status == PresenceStatus.ONLINE:
            online_agents.append(agent)

    return online_agents


async def get_eligible_agents(inbox_id: UUID, db: AsyncSession) -> list[User]:

    agents = await get_online_agents_for_inbox(inbox_id, db)

    eligible_agents = []

    for agent in agents:

        open_chats = await count_agent_open_conversations(agent.id, db)

        if open_chats < agent.max_open_chats:
            eligible_agents.append(agent)

    return eligible_agents


async def select_next_agent(inbox_id: UUID, db: AsyncSession) -> User | None:

    agents = await get_eligible_agents(inbox_id, db)

    if not agents:
        return None

    agents.sort(key=lambda agent: str(agent.id))

    key = f"assignment:last_agent:{inbox_id}"

    last_agent_id = await redis_client.get(key)

    selected_agent = agents[0]

    if last_agent_id:
        for agent in agents:
            if str(agent.id) > last_agent_id:
                selected_agent = agent
                break

    return selected_agent


async def assign_waiting_conversations(db: AsyncSession):

    conversations = await get_unassigned_conversations(db)

    for conversation in conversations:

        inbox = await get_inbox_by_id(conversation.inbox_id, db)

        if not inbox or not inbox.is_active:
            continue

        if not inbox.auto_assignment:
            continue

        agent = await select_next_agent(conversation.inbox_id, db)

        if agent is not None and await assign_if_waiting(conversation.id, agent.id, db):
            await record_activity(
                conversation.id, ActivityEventType.ASSIGNED, db, target_agent_id=agent.id
            )
            await db.commit()
            await redis_client.set(f"assignment:last_agent:{conversation.inbox_id}", str(agent.id))
