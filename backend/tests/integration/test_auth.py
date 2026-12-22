"""Accounts: signup, login, profile and isolation."""

import uuid
from collections.abc import Iterator

import httpx2
import pytest

PROFILE = {"city": "Pune", "diet": "veg", "allergens": ["peanuts"], "default_budget": 400}


@pytest.fixture
def client(db_server: str) -> Iterator[httpx2.Client]:
    with httpx2.Client(base_url=db_server, timeout=30) as client:
        yield client


def signup(client: httpx2.Client, profile: dict = PROFILE) -> dict:
    body = {"email": f"{uuid.uuid4().hex}@example.com", "password": "password123"}
    response = client.post("/api/auth/signup", json=body | {"profile": profile})
    assert response.status_code == 201, response.text
    return body | response.json()


def test_signup_logs_in_and_stores_the_profile(client: httpx2.Client) -> None:
    signup(client)
    profile = client.get("/api/me/profile").json()["profile"]
    assert profile["allergens"] == ["peanut"]
    assert profile["default_budget"] == 400


def test_login_logout(client: httpx2.Client) -> None:
    account = signup(client)
    old_cookie = client.cookies["twiggy_session"]
    assert client.post("/api/auth/logout").status_code == 204
    client.cookies.set("twiggy_session", old_cookie)
    assert client.get("/api/me/profile").status_code == 401  # revoked, not just deleted

    wrong = {"email": account["email"], "password": "nope-nope"}
    assert client.post("/api/auth/login", json=wrong).status_code == 401
    right = {"email": account["email"].upper(), "password": account["password"]}
    assert client.post("/api/auth/login", json=right).status_code == 200


def test_duplicate_email_is_rejected(client: httpx2.Client) -> None:
    account = signup(client)
    body = {"email": account["email"], "password": "password123", "profile": PROFILE}
    assert client.post("/api/auth/signup", json=body).json()["code"] == "EMAIL_TAKEN"


def test_each_user_sees_and_changes_only_their_own_profile(client: httpx2.Client) -> None:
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
def test_profile_requires_a_valid_token(client: httpx2.Client, headers: dict) -> None:
    assert client.get("/api/me/profile", headers=headers).status_code == 401
