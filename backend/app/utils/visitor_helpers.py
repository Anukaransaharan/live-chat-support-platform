from uuid import UUID
from datetime import datetime, timezone

from fastapi import Request, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_visitor_token
from app.models.visitor import Visitor
from app.repositories.inbox_repository import get_by_id
from app.utils.widget_helpers import check_allowed_origin

from app.repositories.visitor_repository import get_visitor_by_id
from app.repositories.visitor_session_repository import get_visitor_session_by_id

bearer_scheme = HTTPBearer(auto_error=False)


async def authenticate_visitor(token: str, db: AsyncSession) -> Visitor:

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired visitor session",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_visitor_token(token)

    if not payload:
        raise unauthorized

    visitor_id = UUID(payload["sub"])
    session_id = UUID(payload["session_id"])
    inbox_id = UUID(payload["inbox_id"])

    session = await get_visitor_session_by_id(session_id, db)

    if not session:
        raise unauthorized

    if session.visitor_id != visitor_id:
        raise unauthorized

    if session.is_revoked:
        raise unauthorized

    if session.expires_at <= datetime.now(timezone.utc):
        raise unauthorized

    visitor = await get_visitor_by_id(visitor_id, db)

    if not visitor:
        raise unauthorized

    if visitor.inbox_id != inbox_id:
        raise unauthorized

    return visitor


async def get_current_visitor(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Visitor:

    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Visitor token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    visitor = await authenticate_visitor(credentials.credentials, db)
    origin = request.headers.get("origin")
    if origin is not None:
        inbox = await get_by_id(visitor.inbox_id, db)
        if not inbox or not inbox.is_active:
            raise HTTPException(403, "Inbox is disabled")
        check_allowed_origin(inbox, origin)
    return visitor
