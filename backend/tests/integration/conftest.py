"""A real Postgres, inside a schema that is dropped afterwards."""

import uuid
from collections.abc import Iterator

import pytest
from live_server import serve
from sqlalchemy import Engine, create_engine, text

from app.core.config import Settings, get_settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.main import create_app
from scripts.seed import seed


@pytest.fixture(scope="session")
def db_schema() -> Iterator[tuple[str, Engine]]:
    url = get_settings().sqlalchemy_url
    if not url:
        pytest.skip("DATABASE_URL is not set")
    schema = f"test_{uuid.uuid4().hex[:12]}"
    engine = create_engine(url, connect_args={"prepare_threshold": None})
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    try:
        scoped = engine.execution_options(schema_translate_map={None: schema})
        Base.metadata.create_all(scoped)
        yield schema, scoped
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


@pytest.fixture(scope="session")
def db_server(db_schema: tuple[str, Engine]) -> Iterator[str]:
    settings = Settings(
        db_schema=db_schema[0],
        public_url="http://localhost:8000",
        allowed_hosts="127.0.0.1",
        eval_tokens_per_minute=10_000,
    )
    with serve(create_app(settings)) as base_url:
        yield base_url


@pytest.fixture(scope="session")
def catalog(db_schema: tuple[str, Engine]) -> None:
    """Load the dataset into the test schema once."""
    seed(db_schema[1])
