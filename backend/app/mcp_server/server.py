"""The Twiggy MCP server and the route that exposes it at /mcp."""

from urllib.parse import urlsplit

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import TokenVerifier
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel
from starlette.routing import Route

from app.core.config import Settings
from app.mcp_server.auth import require_bearer

MCP_PATH = "/mcp"


class WhoAmI(BaseModel):
    user_id: str


def build_mcp_server() -> MCPServer:
    server = MCPServer("Twiggy")

    # Temporary tool to prove auth end to end. The eight ordering tools replace it.
    @server.tool()
    def whoami() -> WhoAmI:
        """Return the id of the authenticated user."""
        token = get_access_token()
        assert token is not None and token.subject, "the route requires a token"
        return WhoAmI(user_id=token.subject)

    return server


def transport_security(settings: Settings) -> TransportSecuritySettings:
    """Allow only our own host names (DNS-rebinding protection)."""
    hosts = [h.strip() for h in settings.allowed_hosts.split(",") if h.strip()]
    public = urlsplit(settings.public_url)
    return TransportSecuritySettings(
        allowed_hosts=[entry for host in hosts for entry in (host, f"{host}:*")],
        allowed_origins=[f"{public.scheme}://{public.netloc}"],
    )


def build_mcp_route(server: MCPServer, verifier: TokenVerifier, settings: Settings) -> Route:
    """An exact /mcp route (no mount, so no redirect to /mcp/).

    The caller must run `server.session_manager.run()` for the app's lifetime.
    """
    sdk_app = server.streamable_http_app(
        streamable_http_path=MCP_PATH,
        stateless_http=True,
        transport_security=transport_security(settings),
    )
    handler = next(r.endpoint for r in sdk_app.routes if getattr(r, "path", None) == MCP_PATH)
    return Route(MCP_PATH, endpoint=require_bearer(handler, verifier))
