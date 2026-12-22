from fastapi import FastAPI

from app.api.routes import health
from app.core.config import Settings, get_settings
from app.web import mount_frontend


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="Twiggy Genie")
    app.include_router(health.router)
    mount_frontend(app, settings.frontend_dist)  # keep last
    return app


app = create_app()
