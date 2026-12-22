"""Deterministic price reference calculation from on-sale listings.

The model never owns a price.  This module snapshots on-sale samples, computes
Decimal quartiles, and falls back to the seller's purchase price only when
there are fewer than three comparable samples.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP
from typing import Literal

from app.conditions import CONDITION_FACTORS
from app.db import Database

PriceScope = Literal["SAME_CONDITION", "CATEGORY", "ALL", "FALLBACK"]

_MIN_PRICE = Decimal("0.01")
_MAX_PRICE = Decimal("99999999.99")
_MIN_SAMPLES = 3
_SAMPLE_LIMIT = 500
_FACTOR_BASIS = "purchasePrice×conditionFactor"
_SAMPLE_BASIS = "P25/P50/P75"


@dataclass(frozen=True)
class PriceReference:
    low: Decimal | None
    mid: Decimal | None
    high: Decimal | None
    sample_count: int
    scope: PriceScope
    basis: str
    confidence: float
    degraded: bool
    fallback_reason: str | None = None

    # Compatibility with callers that used the old two-number shape.
    @property
    def min_price(self) -> Decimal | None:
        return self.low

    @property
    def max_price(self) -> Decimal | None:
        return self.high

    @property
    def source(self) -> str:
        return {
            "SAME_CONDITION": "同分类同成色",
            "CATEGORY": "同分类任意成色",
            "ALL": "全站在售商品",
            "FALLBACK": "按入手价与成色系数估算",
        }.get(self.scope, self.scope)


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _clamp_price(value: Decimal, minimum: Decimal, maximum: Decimal) -> Decimal:
    lower = max(minimum, _MIN_PRICE)
    upper = min(maximum, _MAX_PRICE)
    if lower > upper:
        lower, upper = _MIN_PRICE, _MAX_PRICE
    return _money(max(lower, min(upper, value)))


def _quantile(values: list[Decimal], numerator: int) -> Decimal:
    ordered = sorted(values)
    position = Decimal(len(ordered) - 1) * Decimal(numerator) / Decimal(4)
    lower_index = int(position.to_integral_value(rounding=ROUND_FLOOR))
    upper_index = min(lower_index + 1, len(ordered) - 1)
    fraction = position - Decimal(lower_index)
    return ordered[lower_index] + (ordered[upper_index] - ordered[lower_index]) * fraction


def _sample_range(prices: list[Decimal]) -> tuple[Decimal, Decimal, Decimal]:
    values = sorted(prices)
    low, mid, high = _quantile(values, 1), _quantile(values, 2), _quantile(values, 3)
    minimum, maximum = values[0], values[-1]
    return (
        _clamp_price(low, minimum, maximum),
        _clamp_price(mid, minimum, maximum),
        _clamp_price(high, minimum, maximum),
    )


def _confidence(scope: str, sample_count: int) -> float:
    base = {
        "SAME_CONDITION": 0.90,
        "CATEGORY": 0.70,
        "ALL": 0.50,
    }.get(scope, 0.50)
    sample_factor = min(1.0, 0.35 + 0.65 * min(sample_count, 30) / 30)
    return round(base * sample_factor, 2)


async def resolve_price_reference(
    db: Database,
    *,
    category_id: int | None,
    condition: str,
    purchase_price: Decimal | None,
) -> PriceReference:
    """Resolve a code-owned price reference for a listing.

    Samples are checked in this order and the first scope with at least three
    samples wins: same category+condition, same category (any condition), all
    on-sale listings.  With fewer than three samples the purchase price and a
    condition factor are used.  If even the purchase price is unknown, the
    result honestly has no price numbers.
    """

    if condition not in CONDITION_FACTORS:
        raise ValueError(f"unknown condition: {condition}")

    candidates: list[tuple[PriceScope, int | None, str | None]] = []
    if category_id is not None:
        candidates.extend(
            [
                ("SAME_CONDITION", category_id, condition),
                ("CATEGORY", category_id, None),
            ]
        )
    candidates.append(("ALL", None, None))

    max_samples = 0
    for scope, candidate_category, candidate_condition in candidates:
        prices = await db.fetch_price_samples(
            category_id=candidate_category,
            condition=candidate_condition,
            limit=_SAMPLE_LIMIT,
        )
        max_samples = max(max_samples, len(prices))
        if len(prices) >= _MIN_SAMPLES:
            low, mid, high = _sample_range(prices)
            return PriceReference(
                low=low,
                mid=mid,
                high=high,
                sample_count=len(prices),
                scope=scope,
                basis=_SAMPLE_BASIS,
                confidence=_confidence(scope, len(prices)),
                degraded=False,
                fallback_reason=None,
            )

    if purchase_price is not None:
        factor_low, factor_high = CONDITION_FACTORS[condition]
        purchase = Decimal(purchase_price)
        low = _clamp_price(purchase * factor_low, _MIN_PRICE, _MAX_PRICE)
        high = _clamp_price(purchase * factor_high, _MIN_PRICE, _MAX_PRICE)
        if low > high:
            low, high = high, low
        mid = _clamp_price((low + high) / 2, _MIN_PRICE, _MAX_PRICE)
        return PriceReference(
            low=low,
            mid=mid,
            high=high,
            sample_count=max_samples,
            scope="FALLBACK",
            basis=_FACTOR_BASIS,
            confidence=0.25,
            degraded=True,
            fallback_reason="在售样本不足 3 个，已按入手价与成色系数估算",
        )

    return PriceReference(
        low=None,
        mid=None,
        high=None,
        sample_count=max_samples,
        scope="FALLBACK",
        basis="none",
        confidence=0.0,
        degraded=True,
        fallback_reason="在售样本不足 3 个，且未提供入手价",
    )
