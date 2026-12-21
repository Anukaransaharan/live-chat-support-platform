from uuid import UUID

from fastapi import WebSocketException, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.models.user import User
from app.models.visitor import Visitor
from app.models.conversation import Conversation
from app.repositories.user_repository import get_by_id
from app.utils.visitor_helpers import authenticate_visitor
from app.utils.conversation_helpers import (
    check_staff_conversation_access,
    check_visitor_conversation_access,
)


async def authenticate_staff(token: str, db: AsyncSession) -> User:

    payload = decode_access_token(token)

    if not payload:
        raise WebSocketException(code=1008, reason="Invalid staff token")

    try:
        user_id = UUID(payload["sub"])
    except (ValueError, TypeError, KeyError):
        raise WebSocketException(code=1008, reason="Invalid staff token")

    user = await get_by_id(user_id, db)

    if not user or not user.is_active:
        raise WebSocketException(code=1008, reason="Invalid or inactive user")

    return user


async def authenticate_websocket(
    token: str, db: AsyncSession
) -> tuple[User | Visitor, str]:

    if decode_access_token(token):
        user = await authenticate_staff(token, db)
        return user, "staff"

    try:
        visitor = await authenticate_visitor(token, db)
        return visitor, "visitor"

    except HTTPException:
        raise WebSocketException(code=1008, reason="Invalid visitor token")


async def check_websocket_access(
    conversation_id: UUID, sender: User | Visitor, sender_type: str, db: AsyncSession
) -> Conversation:

    try:
        if sender_type == "staff":
            return await check_staff_conversation_access(conversation_id, sender, db)

        if sender_type == "visitor":
            return await check_visitor_conversation_access(conversation_id, sender, db)

        raise WebSocketException(code=1008, reason="Invalid sender type")

    except HTTPException:
        raise WebSocketException(code=1008, reason="Conversation access denied")
