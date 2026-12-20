from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import LoginRequest, LoginResponse, UserResponse
from app.services.auth_service import login
from app.utils.auth_helpers import get_current_user
from app.models.user import User


router = APIRouter(prefix="/auth", tags=["Authentication"])


# Login API
@router.post("/login", response_model=LoginResponse)
async def login_user(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    return await login(data, db)


# Current user API
@router.get("/me", response_model=UserResponse)
async def current_user(
    user: User = Depends(get_current_user)
):
    return user