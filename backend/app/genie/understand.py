"""What code reads from the user's own words, without asking a model.

Approval, spending limits and allergies decide what may happen, so they are taken
from the message itself and not from a model's reading of it.
"""

import re
from dataclasses import dataclass

from app.domain.guardrails.allergens import KNOWN_ALLERGENS, normalize_allergens

# The whole message must be one of these: "yes, but make it two" is not approval,
# and neither is "theek hai" or "ok".
_YES = re.compile(
    r"(yes|yeah|yep|yup|haan|ha|haanji|haan ji|ji haan)"
    r"( please| confirm(ed)?| go ahead| place( it| the order| order)?| order it)?( please)?"
    r"|(please )?(confirm( it| the order| order)?|go ahead|place (it|the order|order)|order it)"
    r"( please)?"
    # Hinglish: "haan order kar do", "confirm karo".
    r"|((haan|ha|haan ji|ji haan|yes)( ji)? )?((order|confirm|place) )?"
    r"(kar do|kardo|karo|kar dijiye)"
)
_BARE_REFERENCE = re.compile(
    r"(please )?(make (it|that) (two|2|three|3)|double (it|that)|same( again| thing)?|"
    r"(the |my )?usual|one more|add one more"
    r"|(isko |ise |ye )?do kar (do|dijiye)|(wahi|same) wala( (order|do|kar do))?|ek aur)( please)?"
)
_NOT_MONEY = r"(?!\d)(?!\s*(?:min|km|hr|hour|star))"
# "300 ke andar", "300 rupaye tak", "300 se kam".
_LIMIT_AFTER = re.compile(
    r"(\d{2,6})\s*(?:rupaye|rupay|rupees|rs)?\s*"
    r"(?:ke andar|ke under|ke neeche|ke niche|tak\b|se kam|se niche|se neeche)"
)
_HINDI_HUNDREDS = {
    "ek": 1,
    "do": 2,
    "teen": 3,
    "char": 4,
    "chaar": 4,
    "paanch": 5,
    "panch": 5,
    "chhe": 6,
    "che": 6,
    "saat": 7,
    "aath": 8,
    "nau": 9,
}
_SAU = re.compile(rf"\b({'|'.join(_HINDI_HUNDREDS)})\s+sau\b")
_LIMIT = re.compile(
    r"(?:under|below|less than|within|up ?to|max(?:imum)?(?: of)?|not more than|"
    r"(?:limit|budget)(?: to| of| is)?|raise (?:it|the limit|my limit) to)"
    r"\s*(?:₹|rs\.?|inr)?\s*(\d{2,6})" + _NOT_MONEY
)
_ALLERGIC_TO = re.compile(
    r"(?:allergic to|allergy to)\s+([a-z ,]+?)(?=[.;!?]|$| but | so | please)"
)
_HINDI_ALLERGY = re.compile(r"\b([a-z]+) (?:se|ki) allergy")
_HINDI_WITHOUT = re.compile(
    r"\b([a-z]+) (?:ke bina|nahi chahiye|mat dalna|mat daalna)|\bbina ([a-z]+)"
)
_WITHOUT = re.compile(r"(?:\bno|\bwithout)\s+([a-z]+(?: nuts?)?)|\b([a-z]+)[- ](?:free|allergy)\b")


_PAST = re.compile(r"\b(usual|same|again|last time|wahi|pehle wala|phir se)\b")


# A request with no dish, cuisine, meal, taste or limit in it. The whole message must match.
_VAGUE = re.compile(
    r"(please )?((can you )?(order|get|give|bring|show|suggest|recommend)( me| us)? "
    r"|i want |i d like )?"
    r"(something|anything|some food|food)( (nice|good|tasty|yummy|great|to eat|for me))?( please)?"
    r"|(i m |i am |am )?(so |very )?hungry|surprise me|feed me"
    r"|(mujhe )?(bahut )?bh(u|oo)k(h)? lagi( hai)?"
    r"|(mujhe )?kuch (bhi|accha|achha|acha|tasty)( (khila do|khana hai|chahiye|mangao|do))?"
)


def _plain(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def is_yes(text: str) -> bool:
    return bool(_YES.fullmatch(_plain(text)))


def means_past(text: str) -> bool:
    """Words that point at an earlier order, such as "my usual"."""
    return bool(_PAST.search(_plain(text)))


def is_vague(text: str) -> bool:
    """Nothing to search on, so the right move is to ask."""
    return bool(_VAGUE.fullmatch(_plain(text)))


def is_bare_reference(text: str) -> bool:
    """Words like "make it two" that mean nothing without an earlier dish."""
    return bool(_BARE_REFERENCE.fullmatch(_plain(text)))


@dataclass(frozen=True)
class Stated:
    max_total: int | None
    allergens: list[str]


def digits(text: str) -> str:
    """Lower case with amounts as plain numbers: "2,000" and "teen sau"."""
    lowered = re.sub(r"(?<=\d),(?=\d)", "", text.lower())
    return _SAU.sub(lambda m: str(_HINDI_HUNDREDS[m.group(1)] * 100), lowered)


def read_constraints(text: str) -> Stated:
    lowered = digits(text)
    limits = [a or b for a, b in re.findall(f"{_LIMIT.pattern}|{_LIMIT_AFTER.pattern}", lowered)]
    terms: list[str] = []
    for listed in _ALLERGIC_TO.findall(lowered):
        terms += re.split(r",| and | or ", listed)
    terms += _HINDI_ALLERGY.findall(lowered)
    allergens = set(normalize_allergens(terms))
    # "no onion" or "sugar free" are not allergies, so only known allergens count here.
    for pair in [*_WITHOUT.findall(lowered), *_HINDI_WITHOUT.findall(lowered)]:
        allergens.update(
            a for a in normalize_allergens([w for w in pair if w]) if a in KNOWN_ALLERGENS
        )
    return Stated(int(limits[-1]) if limits else None, sorted(allergens))
