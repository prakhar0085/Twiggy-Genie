from fastapi import APIRouter, Request

from app.api.deps import Db, SessionUser
from app.domain.auth import service
from app.schemas.eval import TokenResponse

router = APIRouter(prefix="/api/me/tokens", tags=["tokens"])


@router.post("", status_code=201)
async def create_mcp_token(request: Request, user: SessionUser, db: Db) -> TokenResponse:
    """A token for connecting an external assistant. It is shown only once."""
    days = request.app.state.settings.token_days
    return TokenResponse(token=await service.issue_token(db, user.id, "mcp", days))


@router.delete("", status_code=204)
async def revoke_mcp_tokens(user: SessionUser, db: Db) -> None:
    await service.revoke_user_tokens(db, user.id, "mcp")
