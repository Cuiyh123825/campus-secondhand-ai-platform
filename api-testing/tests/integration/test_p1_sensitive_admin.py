from __future__ import annotations

import uuid

import pytest

from helpers import assert_error, assert_ok

pytestmark = pytest.mark.integration


def product_payload(title: str, description: str = "集成测试商品") -> dict:
    return {
        "title": title,
        "description": description,
        "price": 10.0,
        "originalPrice": 20.0,
        "categoryId": 1,
        "condition": "GOOD",
        "coverImage": None,
    }


def test_sensitive_word_admin_lifecycle(
    validator,
    admin_client,
    user_factory,
    product_factory,
    cleanup,
    db,
):
    word = f"itbad{uuid.uuid4().hex[:8]}"
    forbidden_word = f"itbad{uuid.uuid4().hex[:8]}"
    cleanup.add_sensitive_word(word)
    cleanup.add_sensitive_word(forbidden_word)

    added = admin_client.post(
        "/api/admin/sensitive-words",
        json_body={"word": word},
    )
    assert_ok(added, validator, "p1-sensitive-word")
    assert added.data["word"] == word
    row = db.fetch_one(
        "SELECT word FROM sensitive_word WHERE word=%s",
        (word,),
    )
    assert row["word"] == word

    user = user_factory("sensitive")
    product = product_factory(user)
    product_id = int(product["id"])

    rejected = user.client.post(
        "/api/products",
        json_body=product_payload(
            f"itm3_{uuid.uuid4().hex[:8]} {word} 商品",
            "包含新增敏感词的商品",
        ),
    )
    assert_error(rejected, validator, 400, 40001)
    product_count = db.scalar(
        "SELECT COUNT(*) FROM product WHERE title LIKE %s",
        (f"%{word}%",),
    )
    assert int(product_count) == 0

    rejected_message = user.client.post(
        f"/api/products/{product_id}/messages",
        json_body={"content": f"itm3 留言包含 {word}"},
    )
    assert_error(rejected_message, validator, 400, 40001)
    message_count = db.scalar(
        "SELECT COUNT(*) FROM product_message WHERE product_id=%s AND content LIKE %s",
        (product_id, f"%{word}%"),
    )
    assert int(message_count) == 0

    forbidden = user.client.post(
        "/api/admin/sensitive-words",
        json_body={"word": forbidden_word},
    )
    assert_error(forbidden, validator, 403, 40300)

    refreshed = admin_client.post("/api/admin/sensitive-words/refresh")
    assert_ok(refreshed, validator, "p1-refresh")

    deleted = admin_client.delete(f"/api/admin/sensitive-words/{word}")
    assert deleted.status_code == 200
    assert deleted.code == 0
    row = db.fetch_one(
        "SELECT word FROM sensitive_word WHERE word=%s",
        (word,),
    )
    assert row is None

    created = user.client.post(
        "/api/products",
        json_body=product_payload(
            f"itm3_{uuid.uuid4().hex[:8]} {word} 商品",
            "删除敏感词后恢复发布",
        ),
    )
    assert_ok(created, validator, "p1-product-detail")
    cleanup.add_product(int(created.data["id"]))
