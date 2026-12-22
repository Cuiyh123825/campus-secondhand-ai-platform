from __future__ import annotations

from decimal import Decimal

from tests.support import (
    FakeDB,
    FakeLLM,
    FakeSensitive,
    client_for,
    make_services,
)


def _product(**overrides):
    product = {
        "id": 7,
        "user_id": 1,
        "title": "山地自行车",
        "description": "校内代步，九成新",
        "price": Decimal("600.00"),
        "item_condition": "LIKE_NEW",
        "category_id": 1,
        "category_name": "运动户外",
        "status": "ON_SALE",
        "deleted": 0,
    }
    product.update(overrides)
    return product


def _db(**product_overrides):
    return FakeDB(
        products=[_product(**product_overrides)],
        price_samples={
            (1, "LIKE_NEW"): [
                Decimal("400"),
                Decimal("500"),
                Decimal("600"),
                Decimal("700"),
            ]
        },
    )


def _body(offer: float, **extra):
    return {"productId": 7, "offer": offer, **extra}


def test_negotiation_counter_uses_code_owned_boundaries() -> None:
    llm = FakeLLM(
        chat_results=["你出的 500 元我看到了，550 元可以的话我们走平台订单线下面交。"]
    )
    services = make_services(db=_db(), llm=llm)
    with client_for(services) as client:
        response = client.post("/api/ai/negotiate", json=_body(500))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["action"] == "COUNTER"
    assert data["listingPrice"] == 600.0
    assert data["offer"] == 500.0
    assert data["floorPrice"] == 475.0
    assert data["targetPrice"] == 550.0
    assert data["counterPrice"] == 550.0
    assert data["degraded"] is False
    assert "550" in data["message"]
    assert "议价决策：COUNTER" in llm.chat_calls[0][1]["content"]


def test_negotiation_accepts_at_or_above_target() -> None:
    llm = FakeLLM(
        chat_results=["可以，按你出的 560 元成交，我们走平台订单线下面交。"]
    )
    services = make_services(db=_db(), llm=llm)
    with client_for(services) as client:
        response = client.post("/api/ai/negotiate", json=_body(560))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["action"] == "ACCEPT"
    assert data["counterPrice"] is None


def test_negotiation_walks_away_below_floor() -> None:
    llm = FakeLLM(
        chat_results=["你的 400 元目前低于我的可接受范围，暂时无法成交。"]
    )
    services = make_services(db=_db(), llm=llm)
    with client_for(services) as client:
        response = client.post("/api/ai/negotiate", json=_body(400))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["action"] == "WALK_AWAY"
    assert data["counterPrice"] is None
    assert "无法成交" in data["message"]


def test_negotiation_rejects_model_invented_price_and_uses_template() -> None:
    llm = FakeLLM(chat_results=["500 元太低了，300 元才卖。"])
    services = make_services(db=_db(), llm=llm)
    with client_for(services) as client:
        response = client.post("/api/ai/negotiate", json=_body(500))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["action"] == "COUNTER"
    assert data["degraded"] is True
    assert "安全校验" in data["fallbackReason"]
    assert "300" not in data["message"]
    assert "550.00" in data["message"]


def test_negotiation_requires_seller_ownership() -> None:
    services = make_services(db=_db(), llm=FakeLLM())
    with client_for(services, user_id=2) as client:
        response = client.post("/api/ai/negotiate", json=_body(500))

    assert response.status_code == 403, response.text
    assert response.json()["code"] == 40300


def test_negotiation_rejects_non_public_product() -> None:
    services = make_services(
        db=_db(status="RESERVED"),
        llm=FakeLLM(),
    )
    with client_for(services) as client:
        response = client.post("/api/ai/negotiate", json=_body(500))

    assert response.status_code == 404, response.text
    assert response.json()["code"] == 40401


def test_negotiation_rejects_sensitive_buyer_message() -> None:
    services = make_services(
        db=_db(),
        llm=FakeLLM(),
        sensitive=FakeSensitive(["代考"]),
    )
    with client_for(services) as client:
        response = client.post(
            "/api/ai/negotiate",
            json=_body(500, buyerMessage="代考资料还能便宜吗"),
        )

    assert response.status_code == 400, response.text
    assert response.json()["code"] == 40001


def test_negotiation_declines_when_model_has_no_price() -> None:
    llm = FakeLLM(chat_results=["这个价格我们可以成交。"])
    services = make_services(db=_db(), llm=llm)
    with client_for(services) as client:
        response = client.post("/api/ai/negotiate", json=_body(500))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["degraded"] is True
    assert "未包含明确价格" in data["fallbackReason"]
    assert "550.00" in data["message"]
