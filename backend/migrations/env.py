from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.db import models  # noqa: F401  (registers the tables)
from app.db.base import Base

url = get_settings().sqlalchemy_url
if not url:
    raise SystemExit("DATABASE_URL is not set. Add it to the .env file in the repo root.")

engine = create_engine(url, connect_args={"prepare_threshold": None})
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
