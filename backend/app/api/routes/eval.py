from fastapi import APIRouter, Request

from app.api.deps import Db
from app.domain.auth import service
from app.schemas.eval import EvalTokenRequest, TokenResponse

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post("/token")
async def eval_token(body: EvalTokenRequest, request: Request, db: Db) -> TokenResponse:
    """Create a fresh user with this profile and return its MCP bearer token."""
    user = await service.create_eval_user(db, body.to_profile())
    days = request.app.state.settings.token_days
    return TokenResponse(token=await service.issue_token(db, user.id, "eval", days))
