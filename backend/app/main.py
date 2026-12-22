from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import health
from app.core.config import Settings, get_settings
from app.mcp_server.auth import DevTokenVerifier
from app.mcp_server.server import build_mcp_route, build_mcp_server
from app.web import mount_frontend


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    mcp_server = build_mcp_server()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with mcp_server.session_manager.run():
            yield

    app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
    app.include_router(health.router)
    app.router.routes.append(build_mcp_route(mcp_server, DevTokenVerifier(settings), settings))
    mount_frontend(app, settings.frontend_dist)  # keep last
    return app


app = create_app()
