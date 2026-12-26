"""POST /api/chat: the event stream the web app reads."""

import json
from collections.abc import Iterator

import httpx2
import pytest
from langchain_core.messages import AIMessage
from live_server import serve
from sqlalchemy import Engine
from test_genie import PLAIN, ScriptedModel, wants

from app.core.config import Settings
from app.main import create_app

pytestmark = pytest.mark.usefixtures("catalog")


@pytest.fixture(scope="module")
def chat_server(db_schema: tuple[str, Engine]) -> Iterator[tuple[str, ScriptedModel]]:
    model = ScriptedModel()
    settings = Settings(
        db_schema=db_schema[0],
        allowed_hosts="127.0.0.1",
        chat_messages_per_minute=8,  # per user
        eval_tokens_per_minute=1000,
    )
    with serve(create_app(settings, model=model)) as base_url:
        settings.genie_mcp_url = f"{base_url}/mcp"
        yield base_url, model


def shopper(server: str) -> httpx2.Client:
    body = {"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru"}
    token = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    return httpx2.Client(base_url=server, headers=headers, timeout=60)


def say(client: httpx2.Client, message: str, conversation_id: str | None = None) -> dict:
    """Events by name; tool events are collected in order."""
    body = {"message": message, "conversation_id": conversation_id}
    response = client.post("/api/chat", json=body)
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    events: dict = {"order_of": [], "tools": []}
    for block in response.text.strip().split("\n\n"):
        name_line, data_line = block.split("\n", 1)
        name = name_line.removeprefix("event: ")
        data = json.loads(data_line.removeprefix("data: "))
        events["order_of"].append(name)
        if name.startswith("tool_"):
            events["tools"].append((name, data))
        else:
            events[name] = data
    return events


def test_order_through_the_stream(chat_server) -> None:
    server, model = chat_server
    model.replies = [wants("add_to_cart", dish_id=PLAIN["id"]), AIMessage("Added.")]
    with shopper(server) as client:
        first = say(client, "one of those")
        assert first["order_of"][0] == "conversation" and first["order_of"][-1] == "done"
        trace = [(name, data["name"]) for name, data in first["tools"]]
        assert trace == [
            ("tool_start", "add_to_cart"),
            ("tool_end", "add_to_cart"),
            ("tool_start", "preview_order"),
            ("tool_end", "preview_order"),
        ]
        assert first["tools"][-1][1]["summary"] == f"total ₹{PLAIN['price']}"
        assert first["preview"]["total"] == first["cart"]["total"] == PLAIN["price"]

        assert first["reply"]["awaiting_yes"] is True
        conversation_id = first["conversation"]["id"]
        second = say(client, "yes", conversation_id)  # the preview was remembered
        assert second["order"]["status"] == "PLACED" and second["cart"]["items"] == []
        assert second["reply"]["awaiting_yes"] is False

        said = client.get(f"/api/chat/{conversation_id}").json()
        assert [m["role"] for m in said] == ["user", "assistant", "user", "assistant"]
        assert said[2]["text"] == "yes"


def test_a_conversation_belongs_to_one_user(chat_server) -> None:
    server, model = chat_server
    model.replies = [AIMessage("Hello")]
    with shopper(server) as owner, shopper(server) as other:
        conversation_id = say(owner, "hi")["conversation"]["id"]
        assert other.get(f"/api/chat/{conversation_id}").status_code == 404
        body = {"message": "yes", "conversation_id": conversation_id}
        assert other.post("/api/chat", json=body).status_code == 404


def test_login_and_limits_are_enforced(chat_server) -> None:
    server, model = chat_server
    assert httpx2.post(f"{server}/api/chat", json={"message": "hi"}, timeout=30).status_code == 401
    model.replies = [AIMessage("ok") for _ in range(8)]
    with shopper(server) as client:
        assert client.post("/api/chat", json={"message": ""}).status_code == 422
        codes = [client.post("/api/chat", json={"message": "hi"}).status_code for _ in range(9)]
    assert codes == [200] * 8 + [429]


def test_a_failure_is_reported_in_the_stream(chat_server) -> None:
    server, model = chat_server
    model.replies = []  # the stand-in model now raises
    with shopper(server) as client:
        events = say(client, "something spicy")
    assert events["error"]["code"] == "INTERNAL" and events["order_of"][-1] == "done"
    assert "Traceback" not in events["error"]["message"]


def test_search_results_arrive_as_dishes_the_page_can_show(chat_server) -> None:
    server, model = chat_server
    model.replies = [wants("search_restaurants", query="dosa"), AIMessage("Here you go.")]
    with shopper(server) as client:
        events = say(client, "dosas please")
    finished = next(data for name, data in events["tools"] if name == "tool_end")
    assert 0 < len(finished["dishes"]) <= 6
    first = finished["dishes"][0]
    assert set(first) == {
        "id",
        "name",
        "price",
        "veg_type",
        "spice_level",
        "eta_minutes",
        "restaurant",
    }
    assert first["veg_type"] == "veg"  # the profile still applies
