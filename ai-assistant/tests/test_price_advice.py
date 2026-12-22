from __future__ import annotations

import asyncio
from decimal import Decimal

from app.pricing import resolve_price_reference
from app.schemas import PriceAdviceRequest
from tests.support import FakeDB, FakeLLM, client_for, make_services

PRICE_BODY = {
    "categoryId": 1,
    "condition": "LIKE_NEW",
    "title": "自行车",
    "description": "适合校内通勤",
    "purchasePrice": 800,
}


def run(coro):
    return asyncio.run(coro)


def test_price_reference_prefers_same_condition_then_category_then_all() -> None:
    samples = {
        (1, "LIKE_NEW"): [
            Decimal("100"),
            Decimal("200"),
            Decimal("300"),
            Decimal("400"),
        ],
        (1, None): [Decimal("50"), Decimal("60"), Decimal("70"), Decimal("80")],
        (None, None): [Decimal("10"), Decimal("20"), Decimal("30"), Decimal("40")],
    }
    same = run(
        resolve_price_reference(
            FakeDB(price_samples=samples),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=Decimal("800"),
        )
    )
    assert same.scope == "SAME_CONDITION"
    assert same.low == Decimal("175.00")
    assert same.mid == Decimal("250.00")
    assert same.high == Decimal("325.00")
    assert same.basis == "P25/P50/P75"
    assert same.sample_count == 4

    category = run(
        resolve_price_reference(
            FakeDB(
                price_samples={
                    (1, None): [Decimal("50"), Decimal("60"), Decimal("70"), Decimal("80")],
                    (None, None): [Decimal("10"), Decimal("20"), Decimal("30"), Decimal("40")],
                }
            ),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=Decimal("800"),
        )
    )
    assert category.scope == "CATEGORY"
    assert category.low == Decimal("57.50")
    assert category.high == Decimal("72.50")

    every = run(
        resolve_price_reference(
            FakeDB(
                price_samples={
                    (None, None): [
                        Decimal("10"),
                        Decimal("20"),
                        Decimal("30"),
                        Decimal("40"),
                    ]
                }
            ),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=Decimal("800"),
        )
    )
    assert every.scope == "ALL"
    assert every.low == Decimal("17.50")
    assert every.high == Decimal("32.50")


def test_price_reference_falls_back_to_purchase_price_then_no_numbers() -> None:
    fallback = run(
        resolve_price_reference(
            FakeDB(price_samples={}),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=Decimal("1000"),
        )
    )
    assert fallback.scope == "FALLBACK"
    assert fallback.degraded is True
    assert fallback.low == Decimal("700.00")
    assert fallback.mid == Decimal("775.00")
    assert fallback.high == Decimal("850.00")

    no_numbers = run(
        resolve_price_reference(
            FakeDB(price_samples={}),
            category_id=1,
            condition="LIKE_NEW",
            purchase_price=None,
        )
    )
    assert no_numbers.scope == "FALLBACK"
    assert no_numbers.degraded is True
    assert no_numbers.low is None
    assert no_numbers.mid is None
    assert no_numbers.high is None
    assert no_numbers.basis == "none"


def test_price_reference_rounds_and_clamps_to_currency_bounds() -> None:
    reference = run(
        resolve_price_reference(
            FakeDB(price_samples={}),
            category_id=1,
            condition="NEW",
            purchase_price=Decimal("0.01"),
        )
    )
    assert reference.low == Decimal("0.01")
    assert reference.high == Decimal("0.01")
    assert reference.mid == Decimal("0.01")


def test_price_advice_uses_code_owned_numbers_and_explanation() -> None:
    db = FakeDB(
        price_samples={
            (1, "LIKE_NEW"): [
                Decimal("100"),
                Decimal("200"),
                Decimal("300"),
                Decimal("400"),
            ]
        }
    )
    llm = FakeLLM(
        chat_results=["参考价约 175-325 元，中位价约 250 元，具体可结合成色判断。"]
    )
    services = make_services(db=db, llm=llm)
    with client_for(services) as client:
        response = client.post("/api/ai/price-advice", json=PRICE_BODY)

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["low"] == 175.0
    assert body["mid"] == 250.0
    assert body["high"] == 325.0
    assert body["currency"] == "CNY"
    assert body["scope"] == "SAME_CONDITION"
    assert body["sampleCount"] == 4
    assert body["confidence"] > 0
    assert body["basis"] == "P25/P50/P75"
    assert body["degraded"] is False
    assert body["fallbackReason"] is None
    assert "175" in body["explanation"]
    assert len(llm.chat_calls) == 1


def test_price_advice_rejects_invented_prices_and_contacts_in_explanation() -> None:
    db = FakeDB(
        price_samples={
            (1, "LIKE_NEW"): [
                Decimal("100"),
                Decimal("200"),
                Decimal("300"),
                Decimal("400"),
            ]
        }
    )
    services = make_services(
        db=db,
        llm=FakeLLM(chat_results=["参考价约 1-2 元，加我微信 abcdef123 下单。"]),
    )
    with client_for(services) as client:
        response = client.post("/api/ai/price-advice", json=PRICE_BODY)

    assert response.status_code == 200
    body = response.json()["data"]
    assert body["low"] == 175.0
    assert body["degraded"] is True
    assert "安全校验" in body["fallbackReason"]
    assert "微信" not in body["explanation"]
    assert "175.00-325.00" in body["explanation"]


def test_price_advice_returns_no_numbers_without_samples_or_purchase_price() -> None:
    llm = FakeLLM()
    services = make_services(db=FakeDB(price_samples={}), llm=llm)
    body = {key: value for key, value in PRICE_BODY.items() if key != "purchasePrice"}
    with client_for(services) as client:
        response = client.post("/api/ai/price-advice", json=body)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["low"] is None
    assert data["mid"] is None
    assert data["high"] is None
    assert data["scope"] == "FALLBACK"
    assert data["sampleCount"] == 0
    assert data["degraded"] is True
    assert "未提供入手价" in data["fallbackReason"]
    assert llm.chat_calls == []


def test_price_advice_degrades_on_unexpected_model_error() -> None:
    db = FakeDB(price_samples={})
    request = PriceAdviceRequest(
        category_id=1,
        condition="LIKE_NEW",
        title="自行车",
        purchase_price=Decimal("1000"),
    )
    from app.price_advice import PriceAdviceService
    from tests.support import FakeSensitive, make_settings

    service = PriceAdviceService(
        db=db,
        llm=FakeLLM(chat_results=[RuntimeError("boom")]),
        sensitive=FakeSensitive(),
        settings=make_settings(),
    )
    response = run(service.advise(request))
    assert response.degraded is True
    assert response.low == 700.0
    assert response.high == 850.0
    assert "700.00-850.00" in response.explanation
