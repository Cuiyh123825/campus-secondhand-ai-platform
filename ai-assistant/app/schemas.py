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
