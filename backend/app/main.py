from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import auth, health, profile
from app.core.config import Settings, get_settings
from app.core.errors import DomainError
from app.db.session import Database
from app.mcp_server.auth import DevTokenVerifier
from app.mcp_server.server import build_mcp_route, build_mcp_server
from app.web import mount_frontend


async def domain_error(_: Request, error: DomainError) -> JSONResponse:
    return JSONResponse({"code": error.code, "message": error.message}, status_code=error.status)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    database = Database(settings)
    mcp_server = build_mcp_server()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with mcp_server.session_manager.run():
            yield
        await database.dispose()

    app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
    app.state.settings = settings
    app.state.database = database
    app.add_exception_handler(DomainError, domain_error)
    for router in (health.router, auth.router, profile.router):
        app.include_router(router)
    app.router.routes.append(build_mcp_route(mcp_server, DevTokenVerifier(settings), settings))
    mount_frontend(app, settings.frontend_dist)  # keep last
    return app


app = create_app()
