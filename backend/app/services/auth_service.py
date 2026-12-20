from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.security import verify_password, create_access_token
from app.repositories.user_repository import get_by_email
from app.schemas.auth import LoginRequest, LoginResponse, UserResponse


async def login(data: LoginRequest, db: AsyncSession) -> LoginResponse:

    user = await get_by_email(data.email, db)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    valid_password = await run_in_threadpool(
        verify_password,
        data.password,
        user.password_hash
    )

    if not valid_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    access_token = create_access_token(str(user.id))

    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )