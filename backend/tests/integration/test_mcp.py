"""/mcp over real HTTP: exact path, bearer auth, host check and a tool call."""

import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import httpx2
import pytest
import uvicorn
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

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


@pytest.fixture(scope="module")
def url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    dist: Path = tmp_path_factory.mktemp("dist")
    (dist / "index.html").write_text("<div id=root></div>", encoding="utf-8")
    settings = Settings(
        frontend_dist=dist,
        dev_mcp_token=TOKEN,
        allowed_hosts="127.0.0.1",
        public_url="http://localhost:8000",
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(create_app(settings), log_level="warning"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline, "server did not start"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{sock.getsockname()[1]}/mcp"
    server.should_exit = True
    thread.join(timeout=10)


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
async def test_client_lists_and_calls_a_tool(url: str, mode: str) -> None:
    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {TOKEN}"}) as http:
        async with Client(streamable_http_client(url, http_client=http), mode=mode) as client:
            tools = await client.list_tools()
            result = await client.call_tool("whoami", {})
    assert [t.name for t in tools.tools] == ["whoami"]
    assert result.structured_content == {"user_id": "dev-user"}
