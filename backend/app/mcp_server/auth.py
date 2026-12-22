"""Bearer-token protection for /mcp.

Twiggy issues its own opaque tokens, so this uses the SDK's bearer middleware
without its OAuth settings: no authorization server is advertised to clients.
"""

import secrets

from mcp.server.auth.middleware.auth_context import AuthContextMiddleware
from mcp.server.auth.middleware.bearer_auth import BearerAuthBackend, RequireAuthMiddleware
from mcp.server.auth.provider import AccessToken, TokenVerifier
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.types import ASGIApp

from app.core.config import Settings


class DevTokenVerifier(TokenVerifier):
    """Temporary: accepts one token from DEV_MCP_TOKEN. Replaced by database tokens."""

    def __init__(self, settings: Settings) -> None:
        self._expected = settings.dev_mcp_token

    async def verify_token(self, token: str) -> AccessToken | None:
        if self._expected is None:
            return None
        expected = self._expected.get_secret_value()
        if not expected or not secrets.compare_digest(token.encode(), expected.encode()):
            return None
        return AccessToken(token=token, client_id="dev", scopes=[], subject="dev-user")


def require_bearer(app: ASGIApp, verifier: TokenVerifier) -> ASGIApp:
    """Reject requests without a valid token and expose the caller to tools."""
    guarded = RequireAuthMiddleware(app, required_scopes=[])
    return AuthenticationMiddleware(
        AuthContextMiddleware(guarded), backend=BearerAuthBackend(verifier)
    )
