"""Sentences written by code, so what the user approves is what will happen.

They are Markdown: a blank line starts a new paragraph.
"""


def preview_card(preview: dict) -> str:
    items = "\n".join(
        f"- {item['quantity']} x {item['name']}: ₹{item['line_total']}" for item in preview["items"]
    )
    address = preview["address"]
    where = ", ".join(part for part in (address["address_line"], address["city"]) if part)
    paragraphs = [
        f"Order preview from **{preview['restaurant']['name']}**:",
        items,
        f"**Total ₹{preview['total']}**, about {preview['eta_minutes']} minutes, to {where}.",
        *preview["warnings"],
        'Reply "yes" to place this order.',
    ]
    return "\n\n".join(paragraphs)


def second_yes(total: int, limit: int) -> str:
    return f"This order is **₹{total}**, above ₹{limit}. Please say yes once more to place it."


def placed(order: dict) -> str:
    return (
        f"**Order placed.** ₹{order['total']}, arriving in about {order['eta_minutes']} minutes."
        f"\n\nOrder number {order['order_id'][:8]}. I will post updates here."
    )


def over_limit(total: int | None) -> str:
    amount = f"₹{total}" if total else "more than your limit"
    return (
        f"That would cost **{amount}**, over the limit you gave, so I have not changed your cart."
        '\n\nReply "yes" to allow it, or tell me what you would like instead.'
    )


OTHER_RESTAURANT = (
    'Your cart has dishes from another restaurant.\n\nReply "yes" to empty it and add the new '
    "dish, or tell me to keep what you have."
)
WHICH_DISH = "Which dish would you like? Your cart is empty."
WHAT_KIND = "Happy to. Is there a dish or cuisine you feel like, or a price to stay under?"


def no_such_restaurant(name: str, city: str) -> str:
    return (
        f"I could not find **{name}** in {city}, so I have not added anything."
        "\n\nWould you like me to look at other restaurants?"
    )
