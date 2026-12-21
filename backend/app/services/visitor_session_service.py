from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_visitor_token

from app.models.visitor import Visitor
from app.models.visitor_session import VisitorSession
from app.models.pre_chat_field import FieldType

from app.schemas.visitor_session import VisitorSessionCreate, VisitorSessionResponse

from app.repositories.visitor_repository import create_visitor
from app.repositories.visitor_session_repository import create_visitor_session
from app.repositories.pre_chat_field_repository import get_inbox_fields

from app.utils.widget_helpers import validate_widget_key, check_allowed_origin


async def start_visitor_session(
    data: VisitorSessionCreate, origin: str | None, db: AsyncSession
) -> VisitorSessionResponse:

    inbox = await validate_widget_key(data.widget_key, db)

    check_allowed_origin(inbox, origin)

    answers = {}
    name = None
    email = None
    phone = None

    if inbox.pre_chat_enabled:

        fields = await get_inbox_fields(inbox.id, db)

        answers = data.answers

        for field in fields:

            value = answers.get(field.label)

            if not value:
                continue

            if field.field_type == FieldType.EMAIL:
                email = value

            elif field.field_type == FieldType.PHONE:
                phone = value

            elif field.label.lower() in ["name", "full name"]:
                name = value

    expires_at = datetime.now(timezone.utc) + timedelta(
        hours=settings.VISITOR_TOKEN_EXPIRE_HOURS
    )

    try:

        visitor = Visitor(
            inbox_id=inbox.id,
            name=name,
            email=email,
            phone=phone,
            pre_chat_answers=answers,
        )

        visitor = await create_visitor(visitor, db)

        session = VisitorSession(
            visitor_id=visitor.id, expires_at=expires_at, is_revoked=False
        )

        session = await create_visitor_session(session, db)

        token = create_visitor_token(
            visitor_id=visitor.id,
            session_id=session.id,
            inbox_id=inbox.id,
            expires_at=expires_at,
        )

        response = VisitorSessionResponse(
            session_id=session.id,
            access_token=token,
            token_type="bearer",
            expires_at=expires_at,
            visitor=visitor,
        )

        await db.commit()

        return response

    except Exception:
        await db.rollback()
        raise
