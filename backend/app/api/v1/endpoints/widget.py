from uuid import UUID
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.widget import WidgetConfigResponse
from app.services.widget_service import get_widget_config
from app.schemas.visitor_session import VisitorSessionCreate, VisitorSessionResponse

from app.services.visitor_session_service import start_visitor_session

from app.models.visitor import Visitor
from app.utils.visitor_helpers import get_current_visitor
from app.schemas.conversation import ConversationResponse
from app.services.conversation_service import start_conversation
from app.services.conversation_service import list_visitor_conversations

router = APIRouter(prefix="/widget", tags=["Widget"])


@router.get("/config/{widget_key}", response_model=WidgetConfigResponse)
async def widget_config(
    widget_key: UUID, request: Request, db: AsyncSession = Depends(get_db)
):
    origin = request.headers.get("origin")

    return await get_widget_config(widget_key, origin, db)


@router.post("/sessions", response_model=VisitorSessionResponse, status_code=201)
async def create_session(
    data: VisitorSessionCreate, request: Request, db: AsyncSession = Depends(get_db)
):
    origin = request.headers.get("origin")

    return await start_visitor_session(data, origin, db)


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    visitor: Visitor = Depends(get_current_visitor), db: AsyncSession = Depends(get_db)
):
    return await start_conversation(visitor, db)


@router.get("/conversations", response_model=list[ConversationResponse])
async def get_conversations(
    visitor: Visitor = Depends(get_current_visitor), db: AsyncSession = Depends(get_db)
):
    return await list_visitor_conversations(visitor, db)
