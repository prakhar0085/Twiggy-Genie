"""Bearer-token protection for /mcp.

Twiggy issues its own opaque tokens, so this uses the SDK's bearer middleware
without its OAuth settings: no authorization server is advertised to clients.
"""

from mcp.server.auth.middleware.auth_context import AuthContextMiddleware
from mcp.server.auth.middleware.bearer_auth import BearerAuthBackend, RequireAuthMiddleware
from mcp.server.auth.provider import AccessToken, TokenVerifier
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.types import ASGIApp

from app.db.session import Database
from app.domain.auth import service

# A web session cookie is deliberately not accepted here.
MCP_TOKEN_KINDS = ("mcp", "eval", "genie")


class DatabaseTokenVerifier(TokenVerifier):
    def __init__(self, database: Database) -> None:
        self._database = database

    async def verify_token(self, token: str) -> AccessToken | None:
        if not self._database.configured:
            return None
        async with self._database.session() as db:
            user = await service.user_for_token(db, token, MCP_TOKEN_KINDS)
        if user is None:
            return None
        return AccessToken(token=token, client_id="twiggy", scopes=[], subject=str(user.id))


def require_bearer(app: ASGIApp, verifier: TokenVerifier) -> ASGIApp:
    """Reject requests without a valid token and expose the caller to tools."""
    guarded = RequireAuthMiddleware(app, required_scopes=[])
    return AuthenticationMiddleware(
        AuthContextMiddleware(guarded), backend=BearerAuthBackend(verifier)
    )
