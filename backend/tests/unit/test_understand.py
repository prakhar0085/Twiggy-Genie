import pytest
from langchain_core.messages import AIMessage, HumanMessage

from app.genie.graph import drop_invented_limits
from app.genie.understand import is_bare_reference, is_vague, is_yes, read_constraints


@pytest.mark.parametrize(
    "text",
    ["yes", "Yes!", "yes please", "yeah go ahead", "Confirm", "place the order", "haan ji"],
)
def test_clear_approval(text: str) -> None:
    assert is_yes(text)


@pytest.mark.parametrize(
    "text",
    [
        "yes but make it two",
        "no",
        "yes, and add a dessert",
        "maybe",
        "ok",
        "what is the total?",
        "",
    ],
)
def test_anything_else_is_not_approval(text: str) -> None:
    assert not is_yes(text)


@pytest.mark.parametrize(
    ("text", "limit"),
    [
        ("something spicy under 300", 300),
        ("under ₹2,000 please", 2000),
        ("my budget is 450", 450),
        ("raise it to 700", 700),
        ("arrives within 30 minutes", None),
        ("within 30 minutes under 250", 250),
        ("order 10 paneer biryanis", None),
    ],
)
def test_spending_limits(text: str, limit: int | None) -> None:
    assert read_constraints(text).max_total == limit


@pytest.mark.parametrize(
    ("text", "allergens"),
    [
        ("spicy food, no peanuts", ["peanut"]),
        ("I am allergic to soy and sesame", ["sesame", "soy"]),
        ("jain food, gluten free", ["gluten"]),
        ("a vegetarian dinner without dairy under 350", ["dairy"]),
        ("I have a nut allergy", ["peanut", "tree_nut"]),
        ("no onion, sugar free", []),
    ],
)
def test_allergies(text: str, allergens: list[str]) -> None:
    assert read_constraints(text).allergens == allergens


def test_words_that_need_an_earlier_dish() -> None:
    assert is_bare_reference("make it two") and is_bare_reference("Same again, please")
    assert not is_bare_reference("make it two masala dosas")


@pytest.mark.parametrize(("sent", "kept"), [(300, True), (2000, True), (500, False)])
def test_only_a_limit_the_user_typed_is_passed_on(sent: int, kept: bool) -> None:
    call = {"name": "add_to_cart", "args": {"dish_id": "D1", "max_total": sent}, "id": "1"}
    reply = AIMessage(content="", tool_calls=[call])
    said = [HumanMessage("spicy, 300 rupees max"), HumanMessage("or up to ₹2,000")]
    assert ("max_total" in drop_invented_limits(reply, said).tool_calls[0]["args"]) is kept


@pytest.mark.parametrize(
    "text", ["something nice", "I'm hungry", "order something", "surprise me", "get me food please"]
)
def test_messages_with_nothing_to_search_on(text: str) -> None:
    assert is_vague(text)


@pytest.mark.parametrize(
    "text",
    [
        "something spicy under 300",
        "a light lunch",
        "something sweet",
        "jain food, gluten free",
        "order something from Dosa Junction 7",
        "chicken biryani for two",
    ],
)
def test_messages_that_are_enough_to_act_on(text: str) -> None:
    assert not is_vague(text)


@pytest.mark.parametrize(
    "text", ["haan", "haan ji", "haan order kar do", "order kar do", "confirm karo", "kar do"]
)
def test_hinglish_approval(text: str) -> None:
    assert is_yes(text)


@pytest.mark.parametrize(
    "text",
    [
        "nahi",
        "theek hai",
        "haan lekin do kar do",
        "mat karo",
        "cancel kar do",
        "do kar do",
        "haan par kam teekha",
    ],
)
def test_hinglish_that_is_not_approval(text: str) -> None:
    assert not is_yes(text)


@pytest.mark.parametrize(
    ("text", "limit"),
    [
        ("kuch spicy chahiye 300 ke andar", 300),
        ("250 rupaye tak", 250),
        ("500 se kam mein", 500),
        ("teen sau ke andar kuch teekha", 300),
        ("30 minute mein chahiye", None),
    ],
)
def test_hinglish_limits(text: str, limit: int | None) -> None:
    assert read_constraints(text).max_total == limit


@pytest.mark.parametrize(
    ("text", "allergens"),
    [
        ("mujhe moongphali se allergy hai", ["peanut"]),
        ("bina doodh ke kuch do", ["dairy"]),
        ("kaju nahi chahiye", ["tree_nut"]),
        ("peanut ke bina", ["peanut"]),
        ("pyaz nahi chahiye", []),
    ],
)
def test_hinglish_allergies(text: str, allergens: list[str]) -> None:
    assert read_constraints(text).allergens == allergens


def test_hinglish_references_and_vagueness() -> None:
    assert is_bare_reference("do kar do") and is_bare_reference("wahi wala")
    assert is_vague("bahut bhook lagi hai") and is_vague("kuch accha khila do")
    assert not is_vague("kuch teekha chahiye")
