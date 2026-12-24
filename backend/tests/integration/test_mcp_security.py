"""Attacks on /mcp: bad tokens, replayed or stale confirmations, borrowed identities."""

import asyncio
import uuid

import httpx2
import pytest
from sqlalchemy import Engine
from test_mcp_cart import call, plain_dishes, refusal
from test_mcp_catalog import assistant
from test_mcp_orders import previewed
from test_orders import run_sql

from app.core.security import hash_token

pytestmark = pytest.mark.usefixtures("catalog")

HEADERS = {"Accept": "application/json, text/event-stream"}
CALL_VIEW_CART = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {"name": "view_cart", "arguments": {}},
}


def status_with(server: str, token: str) -> int:
    headers = HEADERS | {"Authorization": f"Bearer {token}"}
    response = httpx2.post(f"{server}/mcp", json=CALL_VIEW_CART, headers=headers, timeout=30)
    return response.status_code


@pytest.mark.parametrize(
    "change",
    ["expires_at = now() - interval '1 second'", "revoked_at = now()"],
    ids=["expired", "revoked"],
)
async def test_a_dead_token_stops_working(
    db_server: str, db_schema: tuple[str, Engine], change: str
) -> None:
    async with assistant(db_server, []) as (_, token):
        assert status_with(db_server, token) == 200
        statement = "UPDATE {schema}.tokens SET " + change + " WHERE token_hash = :hash"
        run_sql(db_schema, statement, hash=hash_token(token))
        assert status_with(db_server, token) == 401


async def test_the_stored_hash_is_not_a_usable_token(db_server: str) -> None:
    async with assistant(db_server, []) as (_, token):
        assert status_with(db_server, hash_token(token)) == 401


async def test_simultaneous_replays_place_one_order(db_server: str) -> None:
    async with assistant(db_server, []) as (client, token):
        confirmation = (await previewed(client))["confirmation_id"]
        results = await asyncio.gather(
            *(client.call_tool("place_order", {"confirmation_id": confirmation}) for _ in range(6))
        )
        assert sum(not r.is_error for r in results) == 1
        orders = httpx2.get(
            f"{db_server}/api/orders",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        ).json()
    assert len(orders) == 1


async def test_an_expired_confirmation_is_refused(
    db_server: str, db_schema: tuple[str, Engine]
) -> None:
    async with assistant(db_server, []) as (client, _):
        confirmation = (await previewed(client))["confirmation_id"]
        run_sql(
            db_schema,
            "UPDATE {schema}.confirmations SET expires_at = now() - interval '1 second' "
            "WHERE id = :id",
            id=confirmation,
        )
        assert "CONFIRMATION_EXPIRED" in await refusal(
            client, "place_order", confirmation_id=confirmation
        )


async def test_a_cart_change_after_preview_voids_it(db_server: str) -> None:
    async with assistant(db_server, []) as (client, _):
        preview = await previewed(client)
        dish = (await plain_dishes(client))[0]
        await call(client, "add_to_cart", dish_id=dish["id"])
        assert "CART_CHANGED" in await refusal(
            client, "place_order", confirmation_id=preview["confirmation_id"]
        )


async def test_naming_another_user_in_the_arguments_changes_nothing(db_server: str) -> None:
    async with assistant(db_server, []) as (victim, token), assistant(db_server, []) as (other, _):
        await previewed(victim)
        profile = httpx2.get(
            f"{db_server}/api/me/profile",
            headers={"Authorization": f"Bearer {token}"},
            timeout=30,
        ).json()
        result = await other.call_tool("view_cart", {"user_id": profile["id"]})
        assert result.is_error or result.structured_content["items"] == []
        result = await other.call_tool("track_order", {"order_id": str(uuid.uuid4())})
        assert result.is_error
