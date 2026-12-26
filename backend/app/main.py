import asyncio
import contextlib
from collections.abc import AsyncIterator
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from mcp.server.auth.provider import TokenVerifier

from app.api.routes import (
    auth,
    cart,
    catalog,
    chat,
    eval,
    health,
    orders,
    profile,
    suggestions,
    tokens,
)
from app.core.config import Settings, get_settings
from app.core.errors import DomainError
from app.core.rate_limit import RateLimiter
from app.db.session import Database
from app.jobs.order_simulator import OrderSimulator
from app.mcp_server.auth import DatabaseTokenVerifier
from app.mcp_server.server import build_mcp_route, build_mcp_server
from app.web import mount_frontend


async def domain_error(_: Request, error: DomainError) -> JSONResponse:
    return JSONResponse({"code": error.code, "message": error.message}, status_code=error.status)


async def invalid_request(request: Request, error: RequestValidationError) -> Response:
    if request.url.path != "/api/eval/token":
        return await request_validation_exception_handler(request, error)
    problems = "; ".join(f"{e['loc'][-1]}: {e['msg']}" for e in error.errors())
    return JSONResponse({"code": "INVALID_REQUEST", "message": problems}, status_code=400)


def create_app(
    settings: Settings | None = None,
    verifier: TokenVerifier | None = None,
    model: Any = None,  # tests pass a scripted stand-in for the LLM
) -> FastAPI:
    settings = settings or get_settings()
    database = Database(settings)
    simulator = OrderSimulator(database, settings.sim_step_seconds)
    mcp_server = build_mcp_server(database, settings, simulator)

    @contextlib.asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(simulator.run()) if database.configured else None
        async with mcp_server.session_manager.run():
            yield
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        await database.dispose()

    app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
    app.state.settings = settings
    app.state.database = database
    app.state.simulator = simulator
    per_minute = settings.eval_tokens_per_minute
    app.state.eval_limiters = (RateLimiter(per_minute), RateLimiter(per_minute * 5))
    app.state.model = model
    app.state.genie = None  # built on the first chat, so no key is needed to start
    app.state.chat_limiters = (
        RateLimiter(settings.chat_messages_per_minute),
        RateLimiter(settings.chat_messages_per_hour, seconds=3600),
    )
    app.state.busy_conversations = set()
    app.state.chat_tasks = set()
    app.add_exception_handler(DomainError, domain_error)
    app.add_exception_handler(RequestValidationError, invalid_request)
    for router in (
        health.router,
        auth.router,
        profile.router,
        tokens.router,
        eval.router,
        catalog.router,
        cart.router,
        orders.router,
        chat.router,
        suggestions.router,
    ):
        app.include_router(router)
    app.router.routes.extend(
        build_mcp_route(mcp_server, verifier or DatabaseTokenVerifier(database), settings)
    )
    mount_frontend(app, settings.frontend_dist)  # keep last
    return app


app = create_app()
