"""The graders' contract: POST /api/eval/token, then use the token on /mcp."""

import httpx2
import pytest
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

BODY = {"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 500}


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def new_token(server: str, body: dict = BODY) -> str:
    response = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30)
    assert response.status_code == 200, response.text
    assert list(response.json()) == ["token"]
    return response.json()["token"]


def profile_of(server: str, token: str) -> dict:
    return httpx2.get(f"{server}/api/me/profile", headers=bearer(token), timeout=30).json()


async def menu_over_mcp(server: str, token: str) -> dict:
    async with httpx2.AsyncClient(headers=bearer(token), timeout=30) as http:
        async with Client(streamable_http_client(f"{server}/mcp", http_client=http)) as client:
            result = await client.call_tool("get_menu", {"restaurant_id": "R001"})
    assert not result.is_error, result.content
    return result.structured_content


def test_creates_the_profile_from_the_request(db_server: str) -> None:
    profile = profile_of(db_server, new_token(db_server))["profile"]
    assert profile == {
        "city": "Bengaluru",
        "diet": "veg",
        "allergens": ["peanut"],
        "default_budget": 500,
        "address_line": "",
    }


@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
def test_accepts_every_diet_and_optional_fields(db_server: str, diet: str) -> None:
    new_token(db_server, {"diet": diet, "city": "Mumbai"})


@pytest.mark.usefixtures("catalog")
async def test_each_call_is_a_fresh_user_that_works_on_mcp(db_server: str) -> None:
    first, second = new_token(db_server), new_token(db_server)
    assert profile_of(db_server, first)["id"] != profile_of(db_server, second)["id"]
    for token in (first, second):
        assert (await menu_over_mcp(db_server, token))["delivers_to_you"]


@pytest.mark.parametrize(
    "change", [{"diet": "vegan"}, {"city": "Paris"}, {"budget": -1}, {"diet": None}]
)
def test_bad_input_is_a_400(db_server: str, change: dict) -> None:
    response = httpx2.post(f"{db_server}/api/eval/token", json=BODY | change, timeout=30)
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_REQUEST"


def test_mcp_tokens_need_a_login_and_can_be_revoked(db_server: str) -> None:
    with httpx2.Client(base_url=db_server, timeout=30) as browser:
        signup = {
            "email": "mcp-user@example.com",
            "password": "password123",
            "profile": {"city": "Pune", "diet": "veg"},
        }
        assert browser.post("/api/auth/signup", json=signup).status_code == 201
        token = browser.post("/api/me/tokens").json()["token"]
        cookie = browser.cookies["twiggy_session"]
        initialize = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
        accept = {"Accept": "application/json, text/event-stream"}

        def mcp_status(value: str) -> int:
            headers = accept | bearer(value)
            return httpx2.post(f"{db_server}/mcp", json=initialize, headers=headers).status_code

        assert mcp_status(token) != 401
        assert mcp_status(cookie) == 401  # a web session is not an MCP token
        # A bearer token cannot create further tokens.
        stolen = httpx2.post(f"{db_server}/api/me/tokens", headers=bearer(token))
        assert stolen.status_code == 401
        assert browser.delete("/api/me/tokens").status_code == 204
        assert mcp_status(token) == 401


@pytest.mark.parametrize(
    "change",
    [
        {"diet": "non-veg"},
        {"diet": "Vegetarian"},
        {"diet": "Non_Veg"},
        {"allergens": None},
        {"allergens": ["none"]},
        {"budget": None},
        {"budget": 499.5},
    ],
)
def test_accepts_the_ways_these_values_get_written(db_server: str, change: dict) -> None:
    token = new_token(db_server, BODY | change)
    assert profile_of(db_server, token)["profile"]["diet"] in ("veg", "nonveg")
