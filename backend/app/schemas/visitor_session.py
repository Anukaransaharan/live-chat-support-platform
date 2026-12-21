from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field

from app.schemas.visitor import VisitorResponse


class VisitorSessionCreate(BaseModel):
    widget_key: UUID
    answers: dict[str, str] = Field(default_factory=dict)


class VisitorSessionResponse(BaseModel):
    session_id: UUID
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    visitor: VisitorResponse
