from __future__ import annotations

from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

Condition = Literal["NEW", "LIKE_NEW", "GOOD", "FAIR"]


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class CopywritingRequest(CamelModel):
    name: str = Field(min_length=1, max_length=50)
    condition: Condition
    purchase_price: Decimal = Field(gt=Decimal("0"), le=Decimal("99999999.99"))
    category_id: int | None = Field(default=None, gt=0)
    keywords: str | None = Field(default=None, max_length=200)

    @field_validator("name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("keywords", mode="before")
    @classmethod
    def strip_keywords(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        value = value.strip()
        return value or None


class CopywritingResponse(CamelModel):
    title: str
    description: str
    suggested_price_min: float
    suggested_price_max: float
    degraded: bool


class PriceAdviceRequest(CamelModel):
    category_id: int = Field(gt=0)
    condition: Condition
    title: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    purchase_price: Decimal | None = Field(
        default=None,
        gt=Decimal("0"),
        le=Decimal("99999999.99"),
    )

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("description", mode="before")
    @classmethod
    def strip_description(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        value = value.strip()
        return value or None


class PriceAdviceResponse(CamelModel):
    low: float | None
    mid: float | None
    high: float | None
    currency: str = "CNY"
    scope: Literal["SAME_CONDITION", "CATEGORY", "ALL", "FALLBACK"]
    sample_count: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    basis: str
    degraded: bool
    explanation: str
    fallback_reason: str | None


class NegotiationRequest(CamelModel):
    product_id: int = Field(gt=0)
    offer: Decimal = Field(gt=Decimal("0"), le=Decimal("99999999.99"))
    buyer_message: str | None = Field(default=None, max_length=200)

    @field_validator("buyer_message", mode="before")
    @classmethod
    def strip_buyer_message(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        value = value.strip()
        return value or None


class NegotiationResponse(CamelModel):
    product_id: int
    title: str
    listing_price: float
    offer: float
    action: Literal["ACCEPT", "COUNTER", "WALK_AWAY"]
    floor_price: float
    target_price: float
    counter_price: float | None
    currency: str = "CNY"
    scope: Literal["SAME_CONDITION", "CATEGORY", "ALL", "FALLBACK"]
    sample_count: int = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    degraded: bool
    message: str
    fallback_reason: str | None


class ProductCard(CamelModel):
    id: int
    title: str
    price: float
    condition: Condition
    category_name: str


class GuideRequest(CamelModel):
    question: str = Field(min_length=1, max_length=500)
    conversation_id: UUID | None = None
    stream: bool = True

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class GuideResponse(CamelModel):
    conversation_id: UUID
    answer: str
    products: list[ProductCard]
    degraded: bool
