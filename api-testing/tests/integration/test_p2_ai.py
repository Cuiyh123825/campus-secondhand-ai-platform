from __future__ import annotations

import uuid

import pytest

from framework import APIClient, load_yaml
from helpers import assert_error, assert_ok, event_names, event_payloads

pytestmark = pytest.mark.integration

P2_INVALID_CASES = load_yaml("p2_invalid")["cases"]
AI_QUERIES = load_yaml("ai_queries")


@pytest.fixture(autouse=True)
def stub_mode(stub_client):
    def set_mode(mode: str, delay: float = 0.0):
        response = stub_client.post(
            "/__stub/control",
            json_body={"mode": mode, "delay": delay},
        )
        assert response.status_code == 200, response.text
        return response

    set_mode("normal", 0.0)
    yield set_mode
    set_mode("normal", 0.0)


@pytest.fixture
def bike_product(user_factory, product_factory):
    user = user_factory("guide")
    return product_factory(
        user,
        title=f"itm3_{uuid.uuid4().hex[:8]} 自行车",
        description="校园代步自行车，九成新，轻便好骑，支持校内面交。",
        price=350.0,
        originalPrice=800.0,
        categoryId=4,
        condition="LIKE_NEW",
    )


def stream_events(ai_client, payload: dict):
    with ai_client.stream_sse(
        "POST",
        "/api/ai/guide",
        json_body=payload,
    ) as stream:
        assert stream.status_code == 200
        content_type = stream.header("content-type") or ""
        assert "text/event-stream" in content_type.lower()
        return event_payloads(stream.collect())


def test_p2_health(validator, ai_client):
    response = ai_client.get("/health")
    assert_ok(response, validator, "p2-health")
    assert response.data["status"] == "UP"


def test_ai_requires_auth(config):
    client = APIClient(
        config.ai_base_url,
        timeout=(config.http.connect_timeout, config.http.read_timeout),
        verify_ssl=config.http.verify_ssl,
        label="ai-unauth",
    )
    try:
        response = client.post("/api/ai/guide", json_body={"question": "自行车"})
    finally:
        client.close()
    assert response.status_code == 401, response.text


def test_price_advice_with_samples(ai_client, user_factory, product_factory):
    owner = user_factory("price")
    for price in (120.0, 180.0, 260.0):
        product_factory(
            owner,
            title=f"itm3_price_{uuid.uuid4().hex[:8]} 山地自行车",
            price=price,
            originalPrice=price * 2,
            categoryId=4,
            condition="LIKE_NEW",
        )

    response = ai_client.post(
        "/api/ai/price-advice",
        json_body={
            "categoryId": 4,
            "condition": "LIKE_NEW",
            "title": "山地自行车",
            "description": "校内代步，支持面交",
            "purchasePrice": 200.0,
        },
    )
    assert response.status_code == 200, response.text
    assert response.code == 0, response.text
    data = response.data
    assert data["scope"] == "SAME_CONDITION"
    assert data["sampleCount"] >= 3
    assert data["low"] <= data["mid"] <= data["high"]
    assert data["degraded"] is False


def test_price_advice_relaxes_scope_when_category_empty(ai_client):
    response = ai_client.post(
        "/api/ai/price-advice",
        json_body={
            "categoryId": 1,
            "condition": "NEW",
            "title": "无在售样本的分类商品",
        },
    )
    assert response.status_code == 200, response.text
    assert response.code == 0, response.text
    data = response.data
    assert data["scope"] in {"ALL", "FALLBACK"}
    if data["scope"] == "FALLBACK":
        assert data["low"] is None and data["high"] is None
        assert data["degraded"] is True
        assert data["fallbackReason"]
    else:
        assert data["sampleCount"] >= 1
        assert data["low"] <= data["mid"] <= data["high"]


def test_negotiation_requires_seller(validator, ai_client, bike_product):
    response = ai_client.post(
        "/api/ai/negotiate",
        json_body={
            "productId": int(bike_product["id"]),
            "offer": 300.0,
            "buyerMessage": "能便宜一点吗",
        },
    )
    assert_error(response, validator, 403, 40300)


def test_negotiation_seller_flow(validator, config, user_factory, product_factory):
    seller = user_factory("nego")
    product = product_factory(
        seller,
        title=f"itm3_{uuid.uuid4().hex[:8]} 议价自行车",
        price=600.0,
        originalPrice=1000.0,
        categoryId=4,
        condition="LIKE_NEW",
    )
    client = APIClient(
        config.ai_base_url,
        timeout=(config.http.connect_timeout, config.http.read_timeout),
        verify_ssl=config.http.verify_ssl,
        token=seller.token,
        label="ai-seller",
    )
    try:
        response = client.post(
            "/api/ai/negotiate",
            json_body={
                "productId": int(product["id"]),
                "offer": 540.0,
                "buyerMessage": "同学，能少一点吗？",
            },
        )
    finally:
        client.close()

    assert_ok(response, validator, "p2-negotiation")
    data = response.data
    assert data["action"] in {"ACCEPT", "COUNTER", "WALK_AWAY"}
    assert data["floorPrice"] <= data["targetPrice"] <= data["listingPrice"]
    assert data["message"].strip()
    if data["action"] == "COUNTER":
        assert data["counterPrice"] == data["targetPrice"]
    else:
        assert data["counterPrice"] is None


@pytest.mark.parametrize("case", P2_INVALID_CASES, ids=lambda case: case["name"])
def test_p2_validation(case, validator, ai_client):
    response = ai_client.post(case["path"], json_body=case["payload"])
    assert_error(
        response,
        validator,
        int(case["expected_status"]),
        int(case["expected_code"]),
    )


def test_copywriting_normal(validator, ai_client):
    response = ai_client.post(
        "/api/ai/copywriting",
        json_body=AI_QUERIES["copywriting"],
    )
    assert_ok(response, validator, "p2-copywriting")
    assert response.data["suggestedPriceMax"] >= response.data["suggestedPriceMin"]


def test_copywriting_sensitive_input(validator, ai_client):
    payload = dict(AI_QUERIES["copywriting"])
    payload["name"] = f"{AI_QUERIES['sensitive_word']}资料"
    response = ai_client.post("/api/ai/copywriting", json_body=payload)
    assert_error(response, validator, 400, 40001)


def test_copywriting_model_error_fallback(validator, ai_client, stub_mode):
    stub_mode("error", 0.0)
    response = ai_client.post(
        "/api/ai/copywriting",
        json_body=AI_QUERIES["copywriting"],
    )
    assert_ok(response, validator, "p2-copywriting")
    assert response.data["degraded"] is True


def test_copywriting_bad_json_retry(validator, ai_client, stub_mode):
    stub_mode("bad_json", 0.0)
    response = ai_client.post(
        "/api/ai/copywriting",
        json_body=AI_QUERIES["copywriting"],
    )
    assert_ok(response, validator, "p2-copywriting")
    assert response.data["degraded"] is True


def test_copywriting_timeout_fallback(validator, ai_client, stub_mode):
    stub_mode("slow", 5.0)
    response = ai_client.post(
        "/api/ai/copywriting",
        json_body=AI_QUERIES["copywriting"],
    )
    assert_ok(response, validator, "p2-copywriting")
    assert response.data["degraded"] is True


def test_guide_no_result(validator, ai_client):
    response = ai_client.post(
        "/api/ai/guide",
        json_body={
            "question": AI_QUERIES["guide"]["no_result_question"],
            "stream": False,
        },
    )
    assert_ok(response, validator, "p2-guide")
    assert response.data["products"] == []
    assert response.data["degraded"] is True
    assert AI_QUERIES["guide"]["no_result_reply"] in response.data["answer"]


def test_guide_sensitive_input(validator, ai_client):
    response = ai_client.post(
        "/api/ai/guide",
        json_body={
            "question": AI_QUERIES["guide"]["sensitive_question"],
            "stream": False,
        },
    )
    assert_error(response, validator, 400, 40001)


def test_guide_normal(validator, ai_client, bike_product):
    response = ai_client.post(
        "/api/ai/guide",
        json_body={
            "question": AI_QUERIES["guide"]["budget_question"],
            "stream": False,
        },
    )
    assert_ok(response, validator, "p2-guide")
    assert any(
        int(product["id"]) == int(bike_product["id"])
        for product in response.data["products"]
    )
    assert response.data["answer"].strip()


def test_guide_stream_events(validator, ai_client, bike_product):
    events = stream_events(
        ai_client,
        {
            "question": AI_QUERIES["guide"]["budget_question"],
            "stream": True,
        },
    )
    names = [name for name, _ in events]
    assert names[0] == "meta"
    assert "delta" in names
    assert names[-1] == "done"

    meta = next(data for name, data in events if name == "meta")
    done = next(data for name, data in reversed(events) if name == "done")
    conversation_id = meta["conversationId"]
    assert conversation_id
    assert any(
        int(product["id"]) == int(bike_product["id"])
        for product in meta["products"]
    )
    assert done["finishReason"] == "stop"
    assert done["conversationId"] == conversation_id

    second = ai_client.post(
        "/api/ai/guide",
        json_body={
            "question": "有没有自行车",
            "conversationId": conversation_id,
            "stream": False,
        },
    )
    assert_ok(second, validator, "p2-guide")
    assert second.data["conversationId"] == conversation_id


def test_guide_stream_fallback(validator, ai_client, bike_product, stub_mode):
    stub_mode("error", 0.0)
    events = stream_events(
        ai_client,
        {
            "question": AI_QUERIES["guide"]["budget_question"],
            "stream": True,
        },
    )
    names = [name for name, _ in events]
    assert names[0] == "meta"
    assert names[-1] == "done"
    assert "fallback" in names
    fallback = next(data for name, data in events if name == "fallback")
    done = events[-1][1]
    assert fallback["message"]
    assert done["finishReason"] == "fallback"


def test_guide_stream_midstream_error(validator, ai_client, bike_product, stub_mode):
    stub_mode("disconnect", 0.0)
    events = stream_events(
        ai_client,
        {
            "question": AI_QUERIES["guide"]["budget_question"],
            "stream": True,
        },
    )
    names = [name for name, _ in events]
    assert names[0] == "meta"
    assert names[-1] == "done"
    assert "delta" in names
    assert "error" in names
    error = next(data for name, data in events if name == "error")
    done = events[-1][1]
    assert error["message"]
    assert done["finishReason"] == "error"
