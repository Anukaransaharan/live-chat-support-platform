from datetime import datetime, timedelta, timezone

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import settings

password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hasher.verify(plain_password, hashed_password)


def create_access_token(user_id: str) -> str:

    now = datetime.now(timezone.utc)

    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {"sub": str(user_id), "iat": now, "exp": expire, "type": "access"}

    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> dict | None:

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp", "type"]},
        )

        if payload.get("type") != "access":
            return None

        return payload

    except InvalidTokenError:
        return None


from datetime import datetime, timezone
from uuid import UUID
import jwt

from app.core.config import settings


def create_visitor_token(
    visitor_id: UUID, session_id: UUID, inbox_id: UUID, expires_at: datetime
) -> str:

    payload = {
        "sub": str(visitor_id),
        "session_id": str(session_id),
        "inbox_id": str(inbox_id),
        "type": "visitor",
        "iat": datetime.now(timezone.utc),
        "exp": expires_at,
    }

    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_visitor_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={
                "require": ["sub", "session_id", "inbox_id", "type", "iat", "exp"]
            },
        )

        if payload["type"] != "visitor":
            return None

        UUID(payload["sub"])
        UUID(payload["session_id"])
        UUID(payload["inbox_id"])

        return payload

    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError):
        return None
