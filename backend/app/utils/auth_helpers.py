from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.repositories.user_repository import get_by_id
from app.models.user import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


# Find details of the current user from the access token in the Authorization header
async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not credentials:
        raise unauthorized

    payload = decode_access_token(credentials.credentials)

    if not payload:
        raise unauthorized

    try:
        user_id = UUID(payload["sub"])
    except (ValueError, KeyError, TypeError):
        raise unauthorized

    user = await get_by_id(user_id, db)

    if not user or not user.is_active:
        raise unauthorized

    return user


async def check_admin_role(
    user: User = Depends(get_current_user)
) -> User:

    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return user


