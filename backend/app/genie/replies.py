"""Sentences written by code, so what the user approves is what will happen."""


def preview_card(preview: dict) -> str:
    lines = [f"Order preview from {preview['restaurant']['name']}:"]
    lines += [
        f"- {item['quantity']} x {item['name']}: ₹{item['line_total']}" for item in preview["items"]
    ]
    address = preview["address"]
    where = ", ".join(part for part in (address["address_line"], address["city"]) if part)
    lines.append(f"Total ₹{preview['total']}, about {preview['eta_minutes']} minutes, to {where}.")
    lines += preview["warnings"]
    lines.append('Reply "yes" to place this order.')
    return "\n".join(lines)


def second_yes(total: int, limit: int) -> str:
    return f"This order is ₹{total}, above ₹{limit}. Please say yes once more to place it."


def placed(order: dict) -> str:
    return (
        f"Order placed. Total ₹{order['total']}, arriving in about {order['eta_minutes']} minutes. "
        f"Order id {order['order_id']}."
    )


def over_limit(total: int | None) -> str:
    amount = f"₹{total}" if total else "more than your limit"
    return (
        f"That would cost {amount}, over the limit you gave, so I have not changed your cart. "
        'Reply "yes" to allow it, or tell me what you would like instead.'
    )


OTHER_RESTAURANT = (
    'Your cart has dishes from another restaurant. Reply "yes" to empty it and add the new '
    "dish, or tell me to keep what you have."
)
WHICH_DISH = "Which dish would you like? Your cart is empty."
