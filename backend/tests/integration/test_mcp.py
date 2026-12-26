"""/mcp over real HTTP: exact path, bearer auth, host check and a tool call."""

from collections.abc import Iterator

import httpx2
import pytest
from live_server import serve
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.server.auth.provider import AccessToken, TokenVerifier

from app.core.config import Settings
from app.main import create_app

TOKEN = "test-token"
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1"},
    },
}
HEADERS = {"Accept": "application/json, text/event-stream"}


class FixedTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        if token != TOKEN:
            return None
        return AccessToken(token=token, client_id="test", scopes=[], subject="test-user")


@pytest.fixture(scope="module")
def url() -> Iterator[str]:
    settings = Settings(allowed_hosts="127.0.0.1", public_url="http://localhost:8000")
    with serve(create_app(settings, FixedTokenVerifier())) as base_url:
        yield f"{base_url}/mcp"


@pytest.mark.parametrize("authorization", [None, "Bearer wrong", "Basic abc", "Bearer"])
def test_rejects_missing_or_bad_token(url: str, authorization: str | None) -> None:
    headers = HEADERS | ({"Authorization": authorization} if authorization else {})
    response = httpx2.post(url, json=INITIALIZE, headers=headers)
    assert response.status_code == 401
    assert "resource_metadata" not in response.headers["www-authenticate"]


def test_answers_on_exact_path_without_redirect(url: str) -> None:
    headers = HEADERS | {"Authorization": f"Bearer {TOKEN}"}
    response = httpx2.post(url, json=INITIALIZE, headers=headers)
    assert response.status_code == 200
    assert "Twiggy" in response.text


def test_rejects_unknown_host(url: str) -> None:
    headers = HEADERS | {"Authorization": f"Bearer {TOKEN}", "Host": "evil.example"}
    assert httpx2.post(url, json=INITIALIZE, headers=headers).status_code == 421


@pytest.mark.parametrize("mode", ["auto", "legacy"])  # current and 2025-era protocol
async def test_client_lists_the_tools(url: str, mode: str) -> None:
    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {TOKEN}"}) as http:
        async with Client(streamable_http_client(url, http_client=http), mode=mode) as client:
            tools = (await client.list_tools()).tools
    # Exactly the names the brief requires.
    assert sorted(t.name for t in tools) == [
        "add_to_cart",
        "cancel_order",
        "get_menu",
        "place_order",
        "preview_order",
        "search_restaurants",
        "track_order",
        "view_cart",
    ]
    assert all(t.output_schema and t.input_schema for t in tools)
    # Identity comes from the token: no tool lets the caller name a user.
    assert not any("user_id" in t.input_schema.get("properties", {}) for t in tools)


def test_a_trailing_slash_works_too(url: str) -> None:
    headers = HEADERS | {"Authorization": f"Bearer {TOKEN}"}
    response = httpx2.post(f"{url}/", json=INITIALIZE, headers=headers)
    assert response.status_code == 200
    assert httpx2.post(f"{url}/", json=INITIALIZE, headers=HEADERS).status_code == 401
