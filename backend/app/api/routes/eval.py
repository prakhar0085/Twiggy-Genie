from fastapi import APIRouter, Depends, Request

from app.api.deps import Db
from app.core.errors import DomainError
from app.domain.auth import service
from app.schemas.eval import EvalTokenRequest, TokenResponse

router = APIRouter(prefix="/api/eval", tags=["eval"])


def limit_rate(request: Request) -> None:
    """The endpoint needs no login by contract, so it is throttled against flooding.

    The second, shared limit still holds if a caller fakes its address.
    """
    per_caller, everyone = request.app.state.eval_limiters
    caller = request.client.host if request.client else "unknown"
    if not (per_caller.allow(caller) and everyone.allow("all")):
        raise DomainError("RATE_LIMITED", "Too many requests. Try again in a minute.", 429)


@router.post("/token", dependencies=[Depends(limit_rate)])
async def eval_token(body: EvalTokenRequest, request: Request, db: Db) -> TokenResponse:
    """Create a fresh user with this profile and return its MCP bearer token."""
    user = await service.create_eval_user(db, body.to_profile())
    days = request.app.state.settings.token_days
    return TokenResponse(token=await service.issue_token(db, user.id, "eval", days))
