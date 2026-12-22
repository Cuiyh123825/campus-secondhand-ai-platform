"""I2 评价与信用：仅已完成订单、仅交易双方、一人一单一次。"""

from __future__ import annotations

import uuid

import pytest

pytestmark = pytest.mark.integration


def _order_request(user, product_id: int, key: str):
    return user.client.post("/api/orders", json_body={"productId": product_id},
                            headers={"Idempotency-Key": key})


def _transition(user, order_id: int, action: str):
    return user.client.post(f"/api/orders/{order_id}/{action}",
                            headers={"Idempotency-Key": f"{action}-{uuid.uuid4().hex}"})


def _completed_order(seller, buyer, product_id: int) -> int:
    created = _order_request(buyer, product_id, f"order-{uuid.uuid4().hex}")
    assert created.status_code == 200, created.text
    order_id = int(created.data["id"])
    for user, action in ((seller, "accept"), (seller, "handover"), (buyer, "complete")):
        response = _transition(user, order_id, action)
        assert response.status_code == 200, response.text
        assert response.code == 0, response.text
    return order_id


def test_completed_order_allows_one_review_per_participant_and_builds_credit(
    market_client, user_factory, product_factory
):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    outsider = user_factory("outsider")
    product = product_factory(seller)
    order_id = _completed_order(seller, buyer, int(product["id"]))
    path = f"/api/orders/{order_id}/reviews"

    duplicate_before = buyer.client.post(path, json_body={"rating": 5, "content": "很好"})
    assert duplicate_before.code == 0, duplicate_before.text

    duplicate = buyer.client.post(path, json_body={"rating": 4, "content": "再评一次"})
    assert duplicate.status_code == 409, duplicate.text
    assert duplicate.code == 40901, duplicate.text

    invalid = buyer.client.post(path, json_body={"rating": 6})
    assert invalid.status_code == 400, invalid.text

    outsider_review = outsider.client.post(path, json_body={"rating": 5})
    assert outsider_review.status_code == 403, outsider_review.text

    seller_review = seller.client.post(path, json_body={"rating": 4, "content": "按时面交"})
    assert seller_review.code == 0, seller_review.text
    assert seller_review.data["reviewerRole"] == "SELLER"
    assert seller_review.data["revieweeId"] == buyer.id

    listed = seller.client.get(path)
    assert listed.code == 0, listed.text
    assert len(listed.data) == 2
    assert {item["reviewerRole"] for item in listed.data} == {"BUYER", "SELLER"}
    assert outsider.client.get(path).status_code == 403

    seller_credit = market_client.get(f"/api/users/{seller.id}/credit")
    assert seller_credit.code == 0, seller_credit.text
    assert seller_credit.data["reviewCount"] == 1
    assert seller_credit.data["averageRating"] == 5.0
    assert seller_credit.data["positiveCount"] == 1
    assert seller_credit.data["positiveRate"] == 100.0
    assert seller_credit.data["completedOrderCount"] == 1


def test_pending_order_cannot_be_reviewed(user_factory, product_factory):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    product = product_factory(seller)
    created = _order_request(buyer, int(product["id"]), f"order-{uuid.uuid4().hex}")
    assert created.code == 0, created.text
    order_id = int(created.data["id"])

    response = buyer.client.post(f"/api/orders/{order_id}/reviews", json_body={"rating": 5})

    assert response.status_code == 409, response.text
    assert response.code == 40901, response.text
