from fastapi import APIRouter, Request, Response

from app.api.deps import SESSION_COOKIE, Db
from app.api.routes.profile import user_response
from app.db.models import User
from app.domain.auth import service
from app.schemas.auth import LoginRequest, SignupRequest, UserResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


async def _start_session(request: Request, response: Response, db: Db, user: User) -> None:
    settings = request.app.state.settings
    token = await service.issue_token(db, user.id, "session", settings.session_days)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 86_400,
        httponly=True,
        samesite="lax",
        secure=settings.public_url.startswith("https://"),
    )


@router.post("/signup", status_code=201)
async def signup(body: SignupRequest, request: Request, response: Response, db: Db) -> UserResponse:
    user = await service.signup(db, body.email, body.password, body.profile)
    await _start_session(request, response, db, user)
    return user_response(user)


@router.post("/login")
async def login(body: LoginRequest, request: Request, response: Response, db: Db) -> UserResponse:
    user = await service.authenticate(db, body.email, body.password)
    await _start_session(request, response, db, user)
    return user_response(user)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, db: Db) -> None:
    if token := request.cookies.get(SESSION_COOKIE):
        await service.revoke_token(db, token)
    response.delete_cookie(SESSION_COOKIE)
