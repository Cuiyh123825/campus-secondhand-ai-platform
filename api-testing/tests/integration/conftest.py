"""项目三本地/服务器集成测试公共 fixture。

集成测试需要项目一测试实例（8081）、项目二测试实例（8001）、
stub LLM（9000）、MySQL（campus_market_it）与 Redis 已启动。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Callable

import pytest

from framework import APIClient, DBClient, SchemaValidator, load_config


@dataclass
class TestUser:
    id: int
    username: str
    nickname: str
    password: str
    token: str
    client: APIClient


class CleanupTracker:
    def __init__(self) -> None:
        self.user_ids: list[int] = []
        self.product_ids: list[int] = []
        self.sensitive_words: list[str] = []
        self.clients: list[APIClient] = []

    def add_user(self, user_id: int) -> None:
        if user_id not in self.user_ids:
            self.user_ids.append(user_id)

    def add_product(self, product_id: int) -> None:
        if product_id not in self.product_ids:
            self.product_ids.append(product_id)

    def add_sensitive_word(self, word: str) -> None:
        if word not in self.sensitive_words:
            self.sensitive_words.append(word)

    def add_client(self, client: APIClient) -> None:
        self.clients.append(client)

    def close_clients(self) -> None:
        for client in self.clients:
            client.close()


def _placeholders(values: list[int]) -> str:
    return ",".join(["%s"] * len(values))


def _delete_tracked(db: DBClient, tracker: CleanupTracker) -> None:
    """只清理本测试会话创建的数据；不删除种子与管理员账号。"""

    order_filter: list[str] = []
    order_filter_params: list[Any] = []
    if tracker.product_ids:
        order_filter.append(f"o.product_id IN ({_placeholders(tracker.product_ids)})")
        order_filter_params.extend(tracker.product_ids)
    if tracker.user_ids:
        order_filter.append(f"o.buyer_id IN ({_placeholders(tracker.user_ids)})")
        order_filter_params.extend(tracker.user_ids)
        order_filter.append(f"o.seller_id IN ({_placeholders(tracker.user_ids)})")
        order_filter_params.extend(tracker.user_ids)
    if order_filter:
        rows = db.fetch_all(
            "SELECT o.id FROM trade_order o WHERE " + " OR ".join(order_filter),
            tuple(order_filter_params),
        )
        order_ids = [int(row["id"]) for row in rows]
        if order_ids:
            placeholders = _placeholders(order_ids)
            params = tuple(order_ids)
            db.execute(f"DELETE FROM trade_review WHERE order_id IN ({placeholders})", params)
            db.execute(f"DELETE FROM trade_order_message WHERE order_id IN ({placeholders})", params)
            db.execute(f"DELETE FROM order_status_history WHERE order_id IN ({placeholders})", params)
            db.execute(
                f"DELETE FROM notification WHERE related_type='ORDER' AND related_id IN ({placeholders})",
                params,
            )
            db.execute(f"DELETE FROM trade_order WHERE id IN ({placeholders})", params)

    if tracker.user_ids:
        placeholders = _placeholders(tracker.user_ids)
        params = tuple(tracker.user_ids)
        db.execute(f"DELETE FROM notification WHERE user_id IN ({placeholders})", params)
        db.execute(f"DELETE FROM idempotency_record WHERE user_id IN ({placeholders})", params)

    report_filters: list[str] = []
    report_params: list[Any] = []
    if tracker.user_ids:
        marks = _placeholders(tracker.user_ids)
        report_filters.append(f"reporter_id IN ({marks})")
        report_params.extend(tracker.user_ids)
        report_filters.append(f"(target_type='USER' AND target_id IN ({marks}))")
        report_params.extend(tracker.user_ids)
    if tracker.product_ids:
        marks = _placeholders(tracker.product_ids)
        report_filters.append(f"(target_type='PRODUCT' AND target_id IN ({marks}))")
        report_params.extend(tracker.product_ids)
    if report_filters:
        db.execute("DELETE FROM trade_report WHERE " + " OR ".join(report_filters),
                   tuple(report_params))
        audit_filters: list[str] = []
        audit_params: list[Any] = []
        if tracker.product_ids:
            marks = _placeholders(tracker.product_ids)
            audit_filters.append(f"(target_type='PRODUCT' AND target_id IN ({marks}))")
            audit_params.extend(tracker.product_ids)
        if tracker.user_ids:
            marks = _placeholders(tracker.user_ids)
            audit_filters.append(f"(target_type='USER' AND target_id IN ({marks}))")
            audit_params.extend(tracker.user_ids)
        if audit_filters:
            db.execute("DELETE FROM admin_audit_log WHERE " + " OR ".join(audit_filters),
                       tuple(audit_params))

    if tracker.product_ids:
        placeholders = _placeholders(tracker.product_ids)
        params = tuple(tracker.product_ids)
        db.execute(
            f"DELETE FROM product_favorite WHERE product_id IN ({placeholders})",
            params,
        )
        db.execute(
            f"DELETE FROM product_message WHERE product_id IN ({placeholders})",
            params,
        )
    if tracker.user_ids:
        placeholders = _placeholders(tracker.user_ids)
        params = tuple(tracker.user_ids)
        db.execute(
            f"DELETE FROM product_favorite WHERE user_id IN ({placeholders})",
            params,
        )
        db.execute(
            f"DELETE FROM product_message WHERE user_id IN ({placeholders})",
            params,
        )
    if tracker.product_ids:
        placeholders = _placeholders(tracker.product_ids)
        db.execute(
            f"DELETE FROM product WHERE id IN ({placeholders})",
            tuple(tracker.product_ids),
        )
    if tracker.user_ids:
        placeholders = _placeholders(tracker.user_ids)
        db.execute(
            f"DELETE FROM user WHERE id IN ({placeholders})",
            tuple(tracker.user_ids),
        )
    for word in tracker.sensitive_words:
        db.execute("DELETE FROM sensitive_word WHERE word=%s", (word,))


@pytest.fixture(scope="session")
def config():
    cfg = load_config()
    if not cfg.admin_username or not cfg.admin_password:
        pytest.fail("缺少 ADMIN_USERNAME/ADMIN_PASSWORD，无法登录项目一管理员")
    return cfg


@pytest.fixture(scope="session")
def validator() -> SchemaValidator:
    return SchemaValidator()


@pytest.fixture(scope="session")
def market_client(config):
    client = APIClient(
        config.market_base_url,
        timeout=(config.http.connect_timeout, config.http.read_timeout),
        verify_ssl=config.http.verify_ssl,
        label="market",
    )
    yield client
    client.close()


@pytest.fixture(scope="session")
def ai_client(config, admin_client):
    client = APIClient(
        config.ai_base_url,
        timeout=(config.http.connect_timeout, config.http.read_timeout),
        verify_ssl=config.http.verify_ssl,
        token=admin_client.token,
        label="ai-assistant",
    )
    yield client
    client.close()


@pytest.fixture(scope="session")
def stub_client(config):
    client = APIClient(
        config.stub_base_url,
        timeout=(config.http.connect_timeout, config.http.read_timeout),
        verify_ssl=config.http.verify_ssl,
        label="stub-llm",
    )
    yield client
    client.close()


@pytest.fixture(scope="session")
def db(config):
    client = DBClient(config.db).connect()
    yield client
    client.close()


@pytest.fixture(scope="session")
def cleanup(db):
    tracker = CleanupTracker()
    yield tracker
    try:
        _delete_tracked(db, tracker)
    finally:
        tracker.close_clients()


@pytest.fixture(scope="session")
def admin_client(config, market_client):
    response = market_client.post(
        "/api/auth/login",
        json_body={
            "username": config.admin_username,
            "password": config.admin_password,
        },
    )
    assert response.status_code == 200, response.text
    assert response.code == 0, response.text
    token = response.data["token"]
    client = APIClient(
        config.market_base_url,
        timeout=(config.http.connect_timeout, config.http.read_timeout),
        verify_ssl=config.http.verify_ssl,
        token=token,
        label="admin",
    )
    yield client
    client.close()


@pytest.fixture
def user_factory(config, market_client, cleanup) -> Callable[..., TestUser]:
    def make(prefix: str = "u") -> TestUser:
        suffix = uuid.uuid4().hex[:10]
        username = f"itm3{prefix}_{suffix}"
        password = "Itm3Pass!123"
        nickname = f"ITM3 {suffix}"
        register = market_client.post(
            "/api/auth/register",
            json_body={
                "username": username,
                "password": password,
                "nickname": nickname,
            },
        )
        assert register.status_code == 200, register.text
        assert register.code == 0, register.text
        user_id = int(register.data["id"])
        cleanup.add_user(user_id)

        login = market_client.post(
            "/api/auth/login",
            json_body={"username": username, "password": password},
        )
        assert login.status_code == 200, login.text
        assert login.code == 0, login.text
        token = login.data["token"]
        client = APIClient(
            config.market_base_url,
            timeout=(config.http.connect_timeout, config.http.read_timeout),
            verify_ssl=config.http.verify_ssl,
            token=token,
            label=f"user:{username}",
        )
        cleanup.add_client(client)
        return TestUser(
            id=user_id,
            username=username,
            nickname=nickname,
            password=password,
            token=token,
            client=client,
        )

    return make


@pytest.fixture
def product_factory(cleanup) -> Callable[..., dict]:
    def make(user: TestUser, **overrides) -> dict:
        suffix = uuid.uuid4().hex[:10]
        payload = {
            "title": f"itm3_{suffix} 测试商品",
            "description": "项目三集成测试商品，请勿与种子数据混淆。",
            "price": 350.0,
            "originalPrice": 800.0,
            "categoryId": 4,
            "condition": "LIKE_NEW",
            "coverImage": None,
        }
        payload.update(overrides)
        response = user.client.post("/api/products", json_body=payload)
        assert response.status_code == 200, response.text
        assert response.code == 0, response.text
        product = response.data
        cleanup.add_product(int(product["id"]))
        return product

    return make


@pytest.fixture
def invalid_product(user_factory, product_factory) -> dict:
    user = user_factory("inv")
    return product_factory(user)
