"""Accounts against a real Postgres, inside a schema that is dropped afterwards."""

import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import Settings, get_settings
from app.core.loop import loop_factory
from app.db import models  # noqa: F401
from app.db.base import Base
from app.main import create_app

pytestmark = pytest.mark.skipif(not get_settings().sqlalchemy_url, reason="DATABASE_URL is not set")

PROFILE = {"city": "Pune", "diet": "veg", "allergens": ["peanuts"], "default_budget": 400}


@pytest.fixture(scope="module")
def app():
    schema = f"test_{uuid.uuid4().hex[:12]}"
    engine = create_engine(get_settings().sqlalchemy_url, connect_args={"prepare_threshold": None})
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    try:
        Base.metadata.create_all(engine.execution_options(schema_translate_map={None: schema}))
        yield create_app(Settings(db_schema=schema, public_url="http://testserver"))
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        engine.dispose()


@pytest.fixture(scope="module")
def running_client(app) -> Iterator[TestClient]:
    # One start per app: the MCP session manager cannot be restarted.
    with TestClient(app, backend_options={"loop_factory": loop_factory}) as client:
        yield client


@pytest.fixture
def client(running_client: TestClient) -> TestClient:
    running_client.cookies.clear()
    return running_client


def signup(client: TestClient, profile: dict = PROFILE) -> dict:
    body = {"email": f"{uuid.uuid4().hex}@example.com", "password": "password123"}
    response = client.post("/api/auth/signup", json=body | {"profile": profile})
    assert response.status_code == 201, response.text
    return body | response.json()


def test_signup_logs_in_and_stores_the_profile(client: TestClient) -> None:
    signup(client)
    profile = client.get("/api/me/profile").json()["profile"]
    assert profile["allergens"] == ["peanut"]
    assert profile["default_budget"] == 400


def test_login_logout(client: TestClient) -> None:
    account = signup(client)
    old_cookie = client.cookies["twiggy_session"]
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("twiggy_session", old_cookie)
    assert client.get("/api/me/profile").status_code == 401  # revoked, not just deleted

    wrong = {"email": account["email"], "password": "nope-nope"}
    assert client.post("/api/auth/login", json=wrong).status_code == 401
    right = {"email": account["email"].upper(), "password": account["password"]}
    assert client.post("/api/auth/login", json=right).status_code == 200


def test_duplicate_email_is_rejected(client: TestClient) -> None:
    account = signup(client)
    body = {"email": account["email"], "password": "password123", "profile": PROFILE}
    assert client.post("/api/auth/signup", json=body).json()["code"] == "EMAIL_TAKEN"


def test_each_user_sees_and_changes_only_their_own_profile(client: TestClient) -> None:
    signup(client)
    first_cookie = client.cookies["twiggy_session"]
    client.cookies.clear()
    signup(client, PROFILE | {"city": "Delhi"})
    changed = client.put("/api/me/profile", json=PROFILE | {"city": "Mumbai"})
    assert changed.json()["profile"]["city"] == "Mumbai"

    client.cookies.clear()
    client.cookies.set("twiggy_session", first_cookie)
    assert client.get("/api/me/profile").json()["profile"]["city"] == "Pune"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer twg_made_up"}])
def test_profile_requires_a_valid_token(client: TestClient, headers: dict) -> None:
    assert client.get("/api/me/profile", headers=headers).status_code == 401
