from pydantic import BaseModel, EmailStr, Field

from app.schemas.profile import ProfileData


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    profile: ProfileData


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class UserResponse(BaseModel):
    id: str
    email: str | None
    profile: ProfileData
