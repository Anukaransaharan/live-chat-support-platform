from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class VisitorResponse(BaseModel):
    id: UUID
    inbox_id: UUID
    name: str | None
    email: str | None
    phone: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
