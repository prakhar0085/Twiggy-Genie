"""Tracking, cancelling and the order lifecycle."""

import json
import time

import httpx2
import pytest
from conftest import serve
from sqlalchemy import Engine
from test_orders import Customer, previewed, run_sql

from app.core.config import Settings
from app.main import create_app

pytestmark = pytest.mark.usefixtures("catalog")


@pytest.fixture
def customer(db_server: str) -> Customer:
    return Customer(db_server)


def order(customer: Customer) -> str:
    response = customer.place(previewed(customer))
    assert response.status_code == 201, response.text
    return response.json()["order_id"]


def make_due(db_schema: tuple[str, Engine], order_id: str, seconds_ago: int) -> None:
    run_sql(
        db_schema,
        "UPDATE {schema}.orders SET next_transition_at = now() - make_interval(secs => :ago) "
        "WHERE id = :id",
        ago=seconds_ago,
        id=order_id,
    )


def track(customer: Customer, order_id: str) -> dict:
    return customer.http.get(f"/api/orders/{order_id}").json()


def test_an_order_goes_through_every_status(customer: Customer, db_schema) -> None:
    order_id = order(customer)
    first = track(customer, order_id)
    assert first["status"] == "PLACED" and first["can_cancel"] and first["eta_minutes"] > 0
    make_due(db_schema, order_id, 1)
    assert track(customer, order_id)["status"] == "ACCEPTED"
    make_due(db_schema, order_id, 3600)  # as if the server had been down
    done = track(customer, order_id)
    assert done["status"] == "DELIVERED" and done["eta_minutes"] == 0
    assert [e["status"] for e in done["history"]] == [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]


def test_cancel_before_cooking_only(customer: Customer, db_schema) -> None:
    order_id = order(customer)
    cancelled = customer.http.post(f"/api/orders/{order_id}/cancel").json()
    assert cancelled["status"] == "CANCELLED" and cancelled["eta_minutes"] == 0
    again = customer.http.post(f"/api/orders/{order_id}/cancel")
    assert again.json()["code"] == "NOT_CANCELLABLE"

    late = order(customer)
    make_due(db_schema, late, 61)  # two steps due: preparing
    refused = customer.http.post(f"/api/orders/{late}/cancel")
    assert refused.json()["code"] == "NOT_CANCELLABLE"
    assert track(customer, late)["status"] == "PREPARING"


def test_latest_order_first_and_only_your_own(db_server: str) -> None:
    owner, other = Customer(db_server), Customer(db_server)
    first, second = order(owner), order(owner)
    assert [o["order_id"] for o in owner.http.get("/api/orders").json()] == [second, first]
    assert other.http.get("/api/orders").json() == []
    for response in (
        other.http.get(f"/api/orders/{first}"),
        other.http.post(f"/api/orders/{first}/cancel"),
        owner.http.get("/api/orders/not-an-id"),
    ):
        assert response.status_code == 404
    assert track(owner, first)["status"] != "CANCELLED"


def test_the_simulator_moves_orders_without_anyone_asking(db_schema) -> None:
    schema, engine = db_schema
    settings = Settings(db_schema=schema, sim_step_seconds=1, allowed_hosts="127.0.0.1")
    with serve(create_app(settings)) as server:
        order_id = order(Customer(server))
        query = f'SELECT status FROM "{schema}".orders WHERE id = %(id)s'
        deadline = time.monotonic() + 30
        status = "PLACED"
        while status != "DELIVERED" and time.monotonic() < deadline:
            time.sleep(0.5)
            with engine.connect() as connection:
                status = connection.exec_driver_sql(query, {"id": order_id}).scalar_one()
    assert status == "DELIVERED"


def stream_events(client: httpx2.Client) -> list[tuple[str, list]]:
    response = client.get("/api/orders/stream")
    assert response.headers["content-type"].startswith("text/event-stream")
    events = []
    for block in response.text.strip().split("\n\n"):
        name, data = block.split("\n", 1)
        events.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return events


def test_the_stream_pushes_each_status_and_then_ends(db_schema) -> None:
    settings = Settings(db_schema=db_schema[0], sim_step_seconds=1, allowed_hosts="127.0.0.1")
    with serve(create_app(settings)) as server:
        owner, other = Customer(server), Customer(server)
        order_id = order(owner)
        events = stream_events(owner.http)
        statuses = [data[0]["status"] for name, data in events if name == "orders"]
        assert statuses[-1] == "DELIVERED" and len(statuses) >= 3
        assert events[-1][0] == "done"
        assert all(
            o["order_id"] == order_id for name, data in events if name == "orders" for o in data
        )
        assert stream_events(other.http) == [("orders", []), ("done", {})]


def test_the_stream_needs_a_login(db_server: str) -> None:
    assert httpx2.get(f"{db_server}/api/orders/stream", timeout=30).status_code == 401


def test_the_short_order_number_works_but_only_for_its_owner(db_server: str) -> None:
    owner, other = Customer(db_server), Customer(db_server)
    order_id = order(owner)
    for given in (order_id[:8], f"#{order_id[:8].upper()}", "latest"):
        assert track(owner, given.replace("#", "%23"))["order_id"] == order_id
    assert other.http.get(f"/api/orders/{order_id[:8]}").status_code == 404
    for bad in (order_id[:4], "%25%25%25%25%25%25%25%25"):
        assert owner.http.get(f"/api/orders/{bad}").status_code == 404
    cancelled = owner.http.post(f"/api/orders/{order_id[:8]}/cancel").json()
    assert cancelled["status"] == "CANCELLED"
