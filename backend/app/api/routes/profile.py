from fastapi import APIRouter

from app.api.deps import CurrentUser, Db
from app.db.models import User
from app.domain.auth import service
from app.schemas.auth import UserResponse
from app.schemas.profile import ProfileData

router = APIRouter(prefix="/api/me", tags=["profile"])


def user_response(user: User) -> UserResponse:
    return UserResponse(
        id=str(user.id), email=user.email, profile=ProfileData.model_validate(user.profile)
    )


@router.get("/profile")
async def read_profile(user: CurrentUser) -> UserResponse:
    return user_response(user)


@router.put("/profile")
async def write_profile(body: ProfileData, user: CurrentUser, db: Db) -> UserResponse:
    return user_response(await service.update_profile(db, user, body))
