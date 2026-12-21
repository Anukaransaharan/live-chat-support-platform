from enum import Enum
from pydantic import BaseModel
from uuid import UUID


class PresenceStatus(str, Enum):
    ONLINE = "online"
    BUSY = "busy"
    OFFLINE = "offline"


class PresenceUpdate(BaseModel):
    status: PresenceStatus


class PresenceResponse(BaseModel):
    user_id: UUID
    status: PresenceStatus
