"""An order can only ever come from a fresh, unused preview of the current cart."""

from concurrent.futures import ThreadPoolExecutor

import httpx2
import pytest
from sqlalchemy import Engine, text

from scripts.seed import load_rows

RESTAURANTS, DISHES = load_rows()
OPEN_HERE = {r["id"] for r in RESTAURANTS if r["city"] == "Bengaluru" and r["is_open"]}
PLAIN = [
    d
    for d in DISHES
    if d["restaurant_id"] in OPEN_HERE and d["veg_type"] == "veg" and not d["allergens"]
]
FOOD = PLAIN[0]
MORE = next(d for d in PLAIN[1:] if d["restaurant_id"] == FOOD["restaurant_id"])

pytestmark = pytest.mark.usefixtures("catalog")


class Customer:
    def __init__(self, server: str) -> None:
        body = {"diet": "veg", "city": "Bengaluru", "budget": 500}
        token = httpx2.post(f"{server}/api/eval/token", json=body, timeout=30).json()["token"]
        self.http = httpx2.Client(
            base_url=server, headers={"Authorization": f"Bearer {token}"}, timeout=60
        )

    def add(self, dish: dict = FOOD, **options: object) -> dict:
        return self.http.post("/api/cart/items", json={"dish_id": dish["id"]} | options).json()

    def preview(self, **options: object) -> httpx2.Response:
        return self.http.post("/api/cart/preview", json=options)

    def place(self, confirmation_id: str, **options: object) -> httpx2.Response:
        body = {"confirmation_id": confirmation_id} | options
        return self.http.post("/api/orders", json=body)


@pytest.fixture
def customer(db_server: str) -> Customer:
    return Customer(db_server)


def previewed(customer: Customer, **add: object) -> str:
    customer.add(**add)
    return customer.preview().json()["confirmation_id"]


def refusal(response: httpx2.Response) -> str:
    assert response.status_code == 409, response.text
    return response.json()["code"]


def order_count(db_schema: tuple[str, Engine], confirmation_id: str) -> int:
    schema, engine = db_schema
    query = text(f'SELECT count(*) FROM "{schema}".orders WHERE confirmation_id = :id')
    with engine.connect() as connection:
        return connection.execute(query, {"id": confirmation_id}).scalar_one()


def run_sql(db_schema: tuple[str, Engine], statement: str, **values: object) -> None:
    schema, engine = db_schema
    with engine.begin() as connection:
        connection.execute(text(statement.format(schema=f'"{schema}"')), values)


def test_preview_then_place(customer: Customer) -> None:
    customer.add(quantity=2)
    preview = customer.preview().json()
    assert preview["total"] == 2 * FOOD["price"]
    assert preview["address"]["city"] == "Bengaluru"
    assert preview["eta_minutes"] > FOOD["prep_minutes"]
    assert preview["requires_high_value_ack"] is False

    order = customer.place(
        preview["confirmation_id"], acknowledge_over_budget=preview["over_budget"]
    )
    assert order.status_code == 201, order.text
    assert order.json()["status"] == "PLACED" and order.json()["total"] == preview["total"]
    assert customer.http.get("/api/cart").json()["items"] == []


def test_nothing_without_a_real_confirmation(customer: Customer) -> None:
    assert refusal(customer.preview()) == "CART_EMPTY"
    customer.add()
    assert refusal(customer.place("made-up")) == "CONFIRMATION_INVALID"
    assert customer.http.post("/api/orders", json={}).status_code == 422


def test_a_confirmation_works_once(customer: Customer, db_schema) -> None:
    confirmation = previewed(customer)
    assert customer.place(confirmation).status_code == 201
    customer.add()
    assert refusal(customer.place(confirmation)) == "CONFIRMATION_USED"
    assert order_count(db_schema, confirmation) == 1


def test_simultaneous_calls_make_one_order(customer: Customer, db_schema) -> None:
    confirmation = previewed(customer)
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(lambda _: customer.place(confirmation).status_code, range(8)))
    assert sorted(codes) == [201] + [409] * 7
    assert order_count(db_schema, confirmation) == 1


def test_an_expired_confirmation_is_refused(customer: Customer, db_schema) -> None:
    confirmation = previewed(customer)
    run_sql(
        db_schema,
        "UPDATE {schema}.confirmations SET expires_at = now() - interval '1 second' WHERE id = :id",
        id=confirmation,
    )
    assert refusal(customer.place(confirmation)) == "CONFIRMATION_EXPIRED"


@pytest.mark.parametrize("change", [{"dish": MORE}, {"quantity": 3}])
def test_changing_the_cart_voids_the_preview(customer: Customer, change: dict) -> None:
    confirmation = previewed(customer)
    customer.add(**change)
    assert refusal(customer.place(confirmation)) == "CART_CHANGED"


def test_one_user_cannot_use_anothers_confirmation(db_server: str) -> None:
    owner, thief = Customer(db_server), Customer(db_server)
    confirmation = previewed(owner)
    thief.add()
    assert refusal(thief.place(confirmation)) == "CONFIRMATION_INVALID"
    assert owner.place(confirmation).status_code == 201


def test_a_large_order_needs_a_second_yes(customer: Customer) -> None:
    customer.add(quantity=50)
    preview = customer.preview().json()
    assert preview["total"] > 2000 and preview["requires_high_value_ack"] and preview["over_budget"]
    confirmation = preview["confirmation_id"]
    budget_ok = {"acknowledge_over_budget": True}
    assert refusal(customer.place(confirmation, **budget_ok)) == "HIGH_VALUE_ACK_REQUIRED"
    both = budget_ok | {"acknowledge_high_value": True}
    assert customer.place(confirmation, **both).status_code == 201


def test_an_order_over_the_usual_budget_needs_the_users_ok(customer: Customer) -> None:
    customer.add(quantity=3)
    preview = customer.preview().json()
    assert preview["over_budget"] and preview["total"] <= 2000
    confirmation = preview["confirmation_id"]
    assert refusal(customer.place(confirmation)) == "OVER_BUDGET_ACK_REQUIRED"
    assert customer.http.get("/api/orders").json() == []
    assert customer.place(confirmation, acknowledge_over_budget=True).status_code == 201


def test_a_limit_stated_at_preview_is_kept(customer: Customer) -> None:
    customer.add(quantity=2)
    assert refusal(customer.preview(max_total=FOOD["price"])) == "OVER_LIMIT"
    assert customer.preview(max_total=2 * FOOD["price"]).status_code == 200
    assert customer.add()["code"] == "OVER_LIMIT"


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"diet": "jain"}, None),
        ({"address_line": "221B Baker Street"}, "CART_CHANGED"),
        ({"city": "Mumbai"}, "OUT_OF_CITY"),
    ],
)
def test_a_profile_change_after_preview_is_checked(
    customer: Customer, change: dict, code: str | None
) -> None:
    confirmation = previewed(customer)
    profile = customer.http.get("/api/me/profile").json()["profile"]
    customer.http.put("/api/me/profile", json=profile | change)
    response = customer.place(confirmation)
    if code is None and FOOD["jain_friendly"]:
        assert response.status_code == 201
    else:
        assert refusal(response) == (code or "DIET_CONFLICT")


def test_a_restaurant_closing_after_preview_blocks_the_order(customer: Customer, db_schema) -> None:
    confirmation = previewed(customer)
    close = "UPDATE {schema}.restaurants SET is_open = :open WHERE id = :id"
    run_sql(db_schema, close, open=False, id=FOOD["restaurant_id"])
    try:
        assert refusal(customer.place(confirmation)) == "RESTAURANT_CLOSED"
    finally:
        run_sql(db_schema, close, open=True, id=FOOD["restaurant_id"])
    # The refused attempt did not use up the confirmation.
    assert customer.place(confirmation).status_code == 201
