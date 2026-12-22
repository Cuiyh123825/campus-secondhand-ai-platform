"""I1 交易闭环集成测试：订单、预留、幂等、会话、通知和管理员兜底。"""

from __future__ import annotations

import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

pytestmark = pytest.mark.integration


def _create_order(client, product_id: int, key: str | None = None, **extra):
    body = {"productId": product_id, **extra}
    headers = {"Idempotency-Key": key} if key else None
    return client.post("/api/orders", json_body=body, headers=headers)


def _status(user, order_id: int, **extra):
    return user.client.get(f"/api/orders/{order_id}", **extra)


def test_order_requires_idempotency_key(user_factory, product_factory):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    product = product_factory(seller)

    response = _create_order(buyer.client, int(product["id"]))
    assert response.status_code == 400, response.text


def test_order_full_flow_with_chat_notifications_and_cleanup(
    db, market_client, user_factory, product_factory
):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    outsider = user_factory("outsider")
    product = product_factory(seller)
    product_id = int(product["id"])
    key = f"order-{uuid.uuid4().hex}"

    created = _create_order(
        buyer.client,
        product_id,
        key,
        meetPlace="图书馆门口",
        buyerNote="今晚七点可以吗",
    )
    assert created.status_code == 200, created.text
    assert created.code == 0, created.text
    order = created.data
    order_id = int(order["id"])
    assert order["status"] == "PENDING_SELLER"
    assert order["allowedActions"] == ["CANCEL"]
    assert db.scalar("SELECT status FROM product WHERE id=%s", (product_id,)) == "RESERVED"

    # 重放同键必须返回同一订单；同键不同请求必须冲突。
    replay = _create_order(buyer.client, product_id, key, meetPlace="图书馆门口",
                           buyerNote="今晚七点可以吗")
    assert replay.status_code == 200, replay.text
    assert int(replay.data["id"]) == order_id
    other_product = product_factory(seller)
    conflicting = _create_order(buyer.client, int(other_product["id"]), key)
    assert conflicting.status_code == 409, conflicting.text
    assert db.scalar("SELECT status FROM product WHERE id=%s", (int(other_product["id"]),)) == "ON_SALE"

    # 非参与者看不到订单；公开详情不再展示已预留商品。
    assert _status(outsider, order_id).status_code == 404
    assert market_client.get(f"/api/products/{product_id}").status_code == 404
    assert buyer.client.get("/api/orders", params={"role": "BUYER"}).code == 0
    assert seller.client.get("/api/orders", params={"role": "SELLER"}).code == 0

    accepted = seller.client.post(
        f"/api/orders/{order_id}/accept", headers={"Idempotency-Key": f"accept-{order_id}"}
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.data["status"] == "CONFIRMED"
    assert accepted.data["allowedActions"] == ["HANDOVER", "CANCEL"]
    assert buyer.client.get("/api/orders", params={"role": "BUYER"}).code == 0
    buyer_detail = buyer.client.get(f"/api/orders/{order_id}")
    assert buyer_detail.code == 0
    assert buyer_detail.data["allowedActions"] == ["CANCEL"]
    assert db.scalar("SELECT status FROM product WHERE id=%s", (product_id,)) == "RESERVED"

    assert buyer.client.post(
        f"/api/orders/{order_id}/accept", headers={"Idempotency-Key": f"bad-accept-{order_id}"}
    ).status_code == 403

    message = buyer.client.post(
        f"/api/orders/{order_id}/messages", json_body={"content": "我今晚七点到"}
    )
    assert message.status_code == 200, message.text
    assert message.code == 0
    seller_messages = seller.client.get(f"/api/orders/{order_id}/messages")
    assert seller_messages.code == 0
    assert seller_messages.data["total"] >= 1
    assert outsider.client.post(
        f"/api/orders/{order_id}/messages", json_body={"content": "我不应该能发"}
    ).status_code == 404

    unread = buyer.client.get("/api/notifications/unread-count")
    assert unread.status_code == 200, unread.text
    assert unread.data["count"] >= 1
    notifications = buyer.client.get("/api/notifications")
    assert notifications.code == 0
    assert any(item["type"] == "ORDER_ACCEPTED" for item in notifications.data["records"])

    handed = seller.client.post(
        f"/api/orders/{order_id}/handover", headers={"Idempotency-Key": f"handover-{order_id}"}
    )
    assert handed.status_code == 200, handed.text
    assert handed.data["status"] == "HANDED_OVER"
    assert buyer.client.get(f"/api/orders/{order_id}").data["allowedActions"] == ["COMPLETE"]

    completed = buyer.client.post(
        f"/api/orders/{order_id}/complete", headers={"Idempotency-Key": f"complete-{order_id}"}
    )
    assert completed.status_code == 200, completed.text
    assert completed.data["status"] == "COMPLETED"
    assert db.scalar("SELECT status FROM product WHERE id=%s", (product_id,)) == "SOLD"
    assert _status(buyer, order_id).data["allowedActions"] == []

    second_buyer = user_factory("second")
    blocked = _create_order(second_buyer.client, product_id, f"second-{uuid.uuid4().hex}")
    assert blocked.status_code == 409, blocked.text


def test_order_cancel_releases_product_and_blocks_late_accept(
    db, user_factory, product_factory
):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    product = product_factory(seller)
    product_id = int(product["id"])
    created = _create_order(buyer.client, product_id, f"cancel-{uuid.uuid4().hex}")
    assert created.status_code == 200, created.text
    order_id = int(created.data["id"])

    cancelled = buyer.client.post(
        f"/api/orders/{order_id}/cancel",
        json_body={"reason": "临时有事"},
        headers={"Idempotency-Key": f"cancel-action-{order_id}"},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.data["status"] == "CANCELLED"
    assert db.scalar("SELECT status FROM product WHERE id=%s", (product_id,)) == "ON_SALE"

    late = seller.client.post(
        f"/api/orders/{order_id}/accept", headers={"Idempotency-Key": f"late-accept-{order_id}"}
    )
    assert late.status_code == 409, late.text


def test_two_buyers_race_for_one_product(user_factory, product_factory):
    seller = user_factory("seller")
    first = user_factory("buyer1")
    second = user_factory("buyer2")
    product = product_factory(seller)
    product_id = int(product["id"])

    def attempt(user):
        return _create_order(user.client, product_id, f"race-{user.id}-{uuid.uuid4().hex}")

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(attempt, [first, second]))
    assert sorted(response.status_code for response in responses) == [200, 409], [
        response.text for response in responses
    ]


def test_admin_can_resolve_handed_over_order(db, admin_client, user_factory, product_factory):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    product = product_factory(seller)
    product_id = int(product["id"])
    created = _create_order(buyer.client, product_id, f"admin-{uuid.uuid4().hex}")
    order_id = int(created.data["id"])
    assert seller.client.post(
        f"/api/orders/{order_id}/accept", headers={"Idempotency-Key": f"admin-accept-{order_id}"}
    ).status_code == 200
    assert seller.client.post(
        f"/api/orders/{order_id}/handover", headers={"Idempotency-Key": f"admin-handover-{order_id}"}
    ).status_code == 200

    resolved = admin_client.post(
        f"/api/admin/orders/{order_id}/resolve",
        json_body={"action": "COMPLETE", "reason": "买家已线下确认但未操作"},
        headers={"Idempotency-Key": f"admin-resolve-{order_id}"},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.code == 0, resolved.text
    assert resolved.data["status"] == "COMPLETED"
    assert resolved.data["allowedActions"] == []
    assert db.scalar("SELECT status FROM product WHERE id=%s", (product_id,)) == "SOLD"
    assert buyer.client.post(
        f"/api/orders/{order_id}/complete", headers={"Idempotency-Key": f"after-admin-{order_id}"}
    ).status_code == 409


def test_order_expires_when_pending_too_long(db, user_factory, product_factory):
    seller = user_factory("seller")
    buyer = user_factory("buyer")
    product = product_factory(seller)
    product_id = int(product["id"])
    created = _create_order(buyer.client, product_id, f"expire-{uuid.uuid4().hex}")
    assert created.status_code == 200, created.text
    order_id = int(created.data["id"])
    db.execute(
        "UPDATE trade_order SET expires_at = DATE_SUB(NOW(), INTERVAL 1 MINUTE) WHERE id=%s",
        (order_id,),
    )

    deadline = time.time() + 15
    while time.time() < deadline:
        status = _status(buyer, order_id)
        if status.code == 0 and status.data["status"] == "EXPIRED":
            break
        time.sleep(0.5)
    else:
        raise AssertionError("订单未在过期调度周期内关闭")
    assert db.scalar("SELECT status FROM product WHERE id=%s", (product_id,)) == "ON_SALE"
