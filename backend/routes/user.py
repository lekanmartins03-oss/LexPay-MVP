"""
User routes — profile info.
"""

from fastapi import APIRouter, Depends

from models.user import User
from schemas.user import UserResponse
from services.auth import get_current_user

router = APIRouter(prefix="/api/user", tags=["User"])


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get the current authenticated user's profile."""
    return UserResponse.model_validate(current_user)
