"""I3 运营基础：举报、管理员处置、审计与用户禁用。"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.integration


def _report_id(response) -> int:
    assert response.status_code == 200, response.text
    assert response.code == 0, response.text
    return int(response.data["id"])


def test_product_report_take_down_audit_and_duplicate_guard(
    admin_client, user_factory, product_factory, cleanup, db
):
    seller = user_factory("seller")
    reporter = user_factory("reporter")
    product = product_factory(seller)
    product_id = int(product["id"])

    created = reporter.client.post(
        "/api/reports",
        json_body={
            "targetType": "PRODUCT",
            "targetId": product_id,
            "reason": "疑似虚假信息",
        },
    )
    report_id = _report_id(created)
    assert created.data["status"] == "OPEN"
    assert created.data["targetLabel"] == product["title"]

    duplicate = reporter.client.post(
        "/api/reports",
        json_body={
            "targetType": "PRODUCT",
            "targetId": product_id,
            "reason": "重复举报",
        },
    )
    assert duplicate.status_code == 409, duplicate.text
    assert duplicate.code == 40901, duplicate.text

    pending = admin_client.get("/api/admin/reports?status=OPEN")
    assert pending.status_code == 200, pending.text
    assert pending.code == 0, pending.text
    assert any(int(item["id"]) == report_id for item in pending.data["records"])

    non_admin = reporter.client.get("/api/admin/reports")
    assert non_admin.status_code == 403, non_admin.text

    resolved = admin_client.post(
        f"/api/admin/reports/{report_id}/resolve",
        json_body={"action": "TAKE_DOWN_PRODUCT", "note": "核实后下架"},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.code == 0, resolved.text
    assert resolved.data["status"] == "RESOLVED"
    assert resolved.data["handleNote"] == "核实后下架"

    status = db.scalar("SELECT status FROM product WHERE id=%s", (product_id,))
    assert status == "OFF_SHELF"

    again = admin_client.post(
        f"/api/admin/reports/{report_id}/resolve",
        json_body={"action": "DISMISS"},
    )
    assert again.status_code == 409, again.text
    assert again.code == 40901, again.text

    logs = admin_client.get("/api/admin/audit-logs?page=1&size=50")
    assert logs.status_code == 200, logs.text
    assert logs.code == 0, logs.text
    assert any(
        item["action"] == "REPORT_TAKE_DOWN_PRODUCT"
        and item["targetId"] == product_id
        for item in logs.data["records"]
    )


def test_user_report_disable_blocks_login_and_can_be_restored(
    admin_client, market_client, user_factory, cleanup
):
    reporter = user_factory("reporter")
    seller = user_factory("seller")

    created = reporter.client.post(
        "/api/reports",
        json_body={
            "targetType": "USER",
            "targetId": seller.id,
            "reason": "交易中多次失联",
        },
    )
    report_id = _report_id(created)

    resolved = admin_client.post(
        f"/api/admin/reports/{report_id}/resolve",
        json_body={"action": "DISABLE_USER", "note": "核实后禁用"},
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.code == 0, resolved.text
    assert resolved.data["status"] == "RESOLVED"

    blocked = market_client.post(
        "/api/auth/login",
        json_body={"username": seller.username, "password": seller.password},
    )
    assert blocked.status_code == 401, blocked.text
    assert blocked.code == 40100, blocked.text

    with_token = seller.client.get("/api/auth/me")
    assert with_token.status_code == 401, with_token.text

    users = admin_client.get(f"/api/admin/users?keyword={seller.username}")
    assert users.status_code == 200, users.text
    assert users.code == 0, users.text
    matched = [item for item in users.data["records"] if int(item["id"]) == seller.id]
    assert len(matched) == 1
    assert matched[0]["disabled"] is True

    restored = admin_client.post(f"/api/admin/users/{seller.id}/enable")
    assert restored.status_code == 200, restored.text
    assert restored.code == 0, restored.text
    assert restored.data["disabled"] is False

    login_again = market_client.post(
        "/api/auth/login",
        json_body={"username": seller.username, "password": seller.password},
    )
    assert login_again.status_code == 200, login_again.text
    assert login_again.code == 0, login_again.text

    logs = admin_client.get("/api/admin/audit-logs?page=1&size=50")
    assert logs.code == 0, logs.text
    actions = {(item["action"], int(item["targetId"])) for item in logs.data["records"]}
    assert ("REPORT_DISABLE_USER", seller.id) in actions
    assert ("USER_ENABLE", seller.id) in actions


def test_report_validation_and_unknown_target(
    user_factory, product_factory, cleanup, market_client
):
    reporter = user_factory("reporter")
    product = product_factory(reporter)

    unknown = reporter.client.post(
        "/api/reports",
        json_body={"targetType": "PRODUCT", "targetId": 99999999, "reason": "不存在"},
    )
    assert unknown.status_code == 404, unknown.text
    assert unknown.code == 40401, unknown.text

    self_report = reporter.client.post(
        "/api/reports",
        json_body={"targetType": "USER", "targetId": reporter.id, "reason": "自己"},
    )
    assert self_report.status_code == 400, self_report.text

    anonymous = market_client.post(
        "/api/reports",
        json_body={
            "targetType": "PRODUCT",
            "targetId": int(product["id"]),
            "reason": "未登录",
        },
    )
    assert anonymous.status_code == 401, anonymous.text
    assert anonymous.code == 40100, anonymous.text

    protected = reporter.client.post(
        "/api/admin/reports/1/resolve",
        json_body={"action": "DISMISS"},
    )
    assert protected.status_code == 403, protected.text
    assert protected.code == 40300, protected.text
