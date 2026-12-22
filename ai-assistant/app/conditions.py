"""Canonical second-hand condition labels and price factors.

The labels mirror the values used by the market backend and database:
NEW / LIKE_NEW / GOOD / FAIR.  Keep this mapping as the single source of
truth for prompts, fallback copy and price-reference calculations.
"""

from __future__ import annotations

from decimal import Decimal

CONDITION_LABELS: dict[str, str] = {
    "NEW": "全新",
    "LIKE_NEW": "九成新",
    "GOOD": "七成新",
    "FAIR": "五成新及以下",
}

CONDITION_FACTORS: dict[str, tuple[Decimal, Decimal]] = {
    "NEW": (Decimal("0.85"), Decimal("0.95")),
    "LIKE_NEW": (Decimal("0.70"), Decimal("0.85")),
    "GOOD": (Decimal("0.55"), Decimal("0.70")),
    "FAIR": (Decimal("0.40"), Decimal("0.55")),
}

# Text variants accepted when parsing a buyer's question.  The value is the
# canonical DB condition code, never the user's exact wording.
CONDITION_PATTERNS = sorted(
    [
        ("全新", "NEW"),
        ("九成新", "LIKE_NEW"),
        ("9成新", "LIKE_NEW"),
        ("准新", "LIKE_NEW"),
        ("八成新", "GOOD"),
        ("8成新", "GOOD"),
        ("七成新", "GOOD"),
        ("7成新", "GOOD"),
        ("五成新及以下", "FAIR"),
        ("五成新", "FAIR"),
        ("5成新", "FAIR"),
        ("成色一般", "FAIR"),
        ("一般", "FAIR"),
        ("有瑕疵", "FAIR"),
        ("瑕疵", "FAIR"),
        ("破旧", "FAIR"),
        ("旧", "FAIR"),
    ],
    key=lambda item: len(item[0]),
    reverse=True,
)


def condition_label(condition: str) -> str:
    return CONDITION_LABELS.get(condition, condition)
