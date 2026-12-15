from __future__ import annotations

import uuid

import pytest

from framework import load_yaml
from helpers import assert_error, assert_ok

pytestmark = pytest.mark.integration

P1_INVALID_CASES = load_yaml("p1_invalid")["cases"]


def test_health(validator, market_client):
    response = market_client.get("/api/health")
    assert_ok(response, validator, "p1-health")
    assert response.data["status"] == "UP"


def test_register_login_me(validator, market_client, user_factory):
    user = user_factory("auth")

    me = user.client.get("/api/auth/me")
    assert_ok(me, validator, "p1-user")
    assert me.data["username"] == user.username
    assert me.data["role"] == "USER"

    login = market_client.post(
        "/api/auth/login",
        json_body={"username": user.username, "password": user.password},
    )
    assert_ok(login, validator, "p1-login")
    assert login.data["tokenType"] == "Bearer"
    assert login.data["expiresIn"] > 0

    duplicate = market_client.post(
        "/api/auth/register",
        json_body={
            "username": user.username,
            "password": "AnotherPass!123",
            "nickname": "重复用户",
        },
    )
    assert_error(duplicate, validator, 409, 40901)

    missing = market_client.get("/api/auth/me")
    assert_error(missing, validator, 401, 40100)

    invalid = market_client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not.a.jwt"},
    )
    assert_error(invalid, validator, 401, 40100)


@pytest.mark.parametrize("case", P1_INVALID_CASES, ids=lambda case: case["name"])
def test_p1_validation(case, validator, market_client, admin_client, invalid_product):
    payload = dict(case["payload"])
    override = case.get("override") or {}
    if "word_length" in override:
        payload["word"] = "长" * int(override["word_length"])
    path = case["path"].format(product_id=invalid_product["id"])
    client = admin_client if case["auth"] == "admin" else market_client
    response = client.request(case["method"], path, json_body=payload)
    assert_error(
        response,
        validator,
        int(case["expected_status"]),
        int(case["expected_code"]),
    )


def test_product_lifecycle(validator, market_client, user_factory, cleanup, db):
    user = user_factory("life")
    title = f"itm3_{uuid.uuid4().hex[:10]} 集成测试商品"
    payload = {
        "title": title,
        "description": "生命周期测试商品",
        "price": 350.0,
        "originalPrice": 800.0,
        "categoryId": 4,
        "condition": "LIKE_NEW",
        "coverImage": None,
    }
    create = user.client.post("/api/products", json_body=payload)
    assert_ok(create, validator, "p1-product-detail")
    product = create.data
    product_id = int(product["id"])
    cleanup.add_product(product_id)
    assert product["status"] == "ON_SALE"
    assert product["favoriteCount"] == 0

    public_detail = market_client.get(f"/api/products/{product_id}")
    assert_ok(public_detail, validator, "p1-product-detail")

    search = market_client.get(
        "/api/products",
        params={"page": 1, "size": 10, "keyword": title},
    )
    assert_ok(search, validator, "p1-product-page")
    assert product_id in [item["id"] for item in search.data["records"]]

    new_title = f"{title} 已更新"
    update = user.client.put(
        f"/api/products/{product_id}",
        json_body={
            "title": new_title,
            "description": "更新后的商品描述",
            "price": 399.0,
            "originalPrice": 900.0,
            "categoryId": 4,
            "condition": "GOOD",
            "coverImage": None,
        },
    )
    assert_ok(update, validator, "p1-product-detail")
    assert update.data["title"] == new_title
    assert float(update.data["price"]) == 399.0
    row = db.fetch_one(
        "SELECT title, price, status, deleted FROM product WHERE id=%s",
        (product_id,),
    )
    assert row["title"] == new_title
    assert float(row["price"]) == 399.0
    assert row["deleted"] == 0

    updated_search = market_client.get(
        "/api/products",
        params={"page": 1, "size": 10, "keyword": new_title},
    )
    assert_ok(updated_search, validator, "p1-product-page")
    assert product_id in [item["id"] for item in updated_search.data["records"]]

    off_shelf = user.client.patch(
        f"/api/products/{product_id}/status",
        json_body={"status": "OFF_SHELF"},
    )
    assert_ok(off_shelf, validator, "p1-product-detail")
    assert off_shelf.data["status"] == "OFF_SHELF"

    hidden = market_client.get(f"/api/products/{product_id}")
    assert_error(hidden, validator, 404, 40401)
    hidden_search = market_client.get(
        "/api/products",
        params={"page": 1, "size": 10, "keyword": new_title},
    )
    assert_ok(hidden_search, validator, "p1-product-page")
    assert product_id not in [item["id"] for item in hidden_search.data["records"]]

    mine = user.client.get(
        "/api/products/mine",
        params={"page": 1, "size": 10, "status": "OFF_SHELF"},
    )
    assert_ok(mine, validator, "p1-product-page")
    assert product_id in [item["id"] for item in mine.data["records"]]

    back_on_sale = user.client.patch(
        f"/api/products/{product_id}/status",
        json_body={"status": "ON_SALE"},
    )
    assert_ok(back_on_sale, validator, "p1-product-detail")
    assert back_on_sale.data["status"] == "ON_SALE"

    deleted = user.client.delete(f"/api/products/{product_id}")
    assert deleted.status_code == 200
    assert deleted.code == 0

    gone = market_client.get(f"/api/products/{product_id}")
    assert_error(gone, validator, 404, 40401)
    row = db.fetch_one("SELECT deleted FROM product WHERE id=%s", (product_id,))
    assert row["deleted"] == 1


def test_product_ownership(validator, user_factory, product_factory):
    owner = user_factory("owner")
    other = user_factory("other")
    product = product_factory(owner)
    product_id = int(product["id"])

    update = other.client.put(
        f"/api/products/{product_id}",
        json_body={
            "title": "越权修改",
            "description": "越权修改描述",
            "price": 1.0,
            "originalPrice": 2.0,
            "categoryId": 1,
            "condition": "GOOD",
            "coverImage": None,
        },
    )
    assert_error(update, validator, 403, 40300)

    status = other.client.patch(
        f"/api/products/{product_id}/status",
        json_body={"status": "OFF_SHELF"},
    )
    assert_error(status, validator, 403, 40300)

    delete = other.client.delete(f"/api/products/{product_id}")
    assert_error(delete, validator, 403, 40300)


def test_favorite_flow(validator, market_client, user_factory, product_factory, db):
    owner = user_factory("favowner")
    buyer = user_factory("favbuyer")
    product = product_factory(owner)
    product_id = int(product["id"])

    favorite = buyer.client.post(f"/api/products/{product_id}/favorite")
    assert_ok(favorite, validator, "p1-favorite-state")
    assert favorite.data["favorited"] is True
    assert favorite.data["favoriteCount"] == 1

    count = db.scalar(
        "SELECT COUNT(*) FROM product_favorite WHERE product_id=%s AND user_id=%s",
        (product_id, buyer.id),
    )
    assert int(count) == 1

    again = buyer.client.post(f"/api/products/{product_id}/favorite")
    assert_ok(again, validator, "p1-favorite-state")
    assert again.data["favoriteCount"] == 1
    count = db.scalar(
        "SELECT COUNT(*) FROM product_favorite WHERE product_id=%s AND user_id=%s",
        (product_id, buyer.id),
    )
    assert int(count) == 1

    detail = market_client.get(f"/api/products/{product_id}")
    assert_ok(detail, validator, "p1-product-detail")
    assert detail.data["favoriteCount"] == 1

    favorites = buyer.client.get("/api/favorites", params={"page": 1, "size": 10})
    assert_ok(favorites, validator, "p1-favorite-page")
    record = next(
        (item for item in favorites.data["records"] if item["id"] == product_id),
        None,
    )
    assert record is not None
    assert record["favoritedAt"]

    unfavorite = buyer.client.delete(f"/api/products/{product_id}/favorite")
    assert_ok(unfavorite, validator, "p1-favorite-state")
    assert unfavorite.data["favorited"] is False
    assert unfavorite.data["favoriteCount"] == 0
    count = db.scalar(
        "SELECT COUNT(*) FROM product_favorite WHERE product_id=%s AND user_id=%s",
        (product_id, buyer.id),
    )
    assert int(count) == 0


def test_message_tree_flattening(
    validator,
    market_client,
    user_factory,
    product_factory,
    db,
):
    owner = user_factory("msgowner")
    first = user_factory("msgfirst")
    second = user_factory("msgsecond")
    product = product_factory(owner)
    product_id = int(product["id"])

    root = first.client.post(
        f"/api/products/{product_id}/messages",
        json_body={"content": "itm3 根留言"},
    )
    assert_ok(root, validator, "p1-message-created")
    root_id = int(root.data["id"])
    assert root.data["rootId"] == 0

    child = second.client.post(
        f"/api/products/{product_id}/messages",
        json_body={
            "content": "itm3 回复根留言",
            "rootId": root_id,
            "replyToUserId": first.id,
        },
    )
    assert_ok(child, validator, "p1-message-created")
    child_id = int(child.data["id"])
    assert child.data["rootId"] == root_id

    grandchild = first.client.post(
        f"/api/products/{product_id}/messages",
        json_body={
            "content": "itm3 回复子留言",
            "rootId": child_id,
            "replyToUserId": second.id,
        },
    )
    assert_ok(grandchild, validator, "p1-message-created")
    grandchild_id = int(grandchild.data["id"])
    assert grandchild.data["rootId"] == root_id

    rows = db.fetch_all(
        "SELECT id, root_id FROM product_message WHERE product_id=%s",
        (product_id,),
    )
    by_id = {int(row["id"]): int(row["root_id"]) for row in rows}
    assert by_id[root_id] == 0
    assert by_id[child_id] == root_id
    assert by_id[grandchild_id] == root_id

    tree = market_client.get(f"/api/products/{product_id}/messages")
    assert_ok(tree, validator, "p1-message-tree")
    root_node = next(
        (node for node in tree.data["roots"] if node["id"] == root_id),
        None,
    )
    assert root_node is not None
    assert len(root_node["children"]) == 2
    children = {item["id"]: item for item in root_node["children"]}
    assert children[child_id]["rootId"] == root_id
    assert children[grandchild_id]["rootId"] == root_id
    assert children[grandchild_id]["replyToUserId"] == second.id
    assert children[grandchild_id]["replyToNickname"] == second.nickname

    unauth = market_client.post(
        f"/api/products/{product_id}/messages",
        json_body={"content": "未登录留言"},
    )
    assert_error(unauth, validator, 401, 40100)
