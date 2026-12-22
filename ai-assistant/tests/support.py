from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Iterable

import httpx
import jwt
from fastapi.testclient import TestClient

from app.auth import JwtAuthenticator
from app.config import Settings
from app.dfa import DfaFilter
from app.llm import LLMClient
from app.main import Services, create_app
from tools.stub_llm import create_app as create_stub_app

TEST_JWT_SECRET = "test-secret-0123456789abcdef0123456789abcdef"


def make_token(
    user_id: int = 1,
    *,
    username: str = "tester",
    role: str = "USER",
    secret: str = TEST_JWT_SECRET,
    issuer: str | None = None,
    expires_delta: timedelta = timedelta(hours=1),
    **extra: Any,
) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "userId": user_id,
        "username": username,
        "role": role,
        "iat": now,
        "exp": now + expires_delta,
        **extra,
    }
    if issuer is not None:
        payload["iss"] = issuer
    return jwt.encode(payload, secret, algorithm="HS256")


class FakeDB:
    def __init__(
        self,
        products: list[dict[str, Any]] | None = None,
        price_values: list[Decimal] | None = None,
        price_samples: dict[tuple[int | None, str | None], list[Decimal]] | None = None,
    ) -> None:
        self.categories = [
            {"id": 1, "name": "运动户外"},
            {"id": 2, "name": "数码"},
            {"id": 3, "name": "图书"},
        ]
        self.products = products if products is not None else [
            {
                "id": 1,
                "title": "九成新通勤自行车",
                "description": "刹车灵敏，适合校内通勤",
                "price": Decimal("520.00"),
                "item_condition": "LIKE_NEW",
                "category_name": "运动户外",
                "category_id": 1,
            },
            {
                "id": 2,
                "title": "青轴机械键盘",
                "description": "八成新，手感稳定",
                "price": Decimal("120.00"),
                "item_condition": "GOOD",
                "category_name": "数码",
                "category_id": 2,
            },
        ]
        for product in self.products:
            product.setdefault("user_id", 1)
            product.setdefault("status", "ON_SALE")
            product.setdefault("deleted", 0)
        self.price_values = price_values if price_values is not None else [
            Decimal("400"),
            Decimal("500"),
            Decimal("600"),
            Decimal("700"),
        ]
        self.price_samples = price_samples
        self.search_calls: list[dict[str, Any]] = []
        self.price_calls: list[dict[str, Any]] = []

    async def fetch_sensitive_words(self) -> list[str]:
        return []

    async def fetch_categories(self) -> list[dict[str, Any]]:
        return [dict(category) for category in self.categories]

    async def fetch_category(self, category_id: int) -> dict[str, Any] | None:
        return next(
            (dict(category) for category in self.categories if category["id"] == category_id),
            None,
        )

    async def fetch_product(self, product_id: int) -> dict[str, Any] | None:
        for product in self.products:
            if int(product["id"]) == int(product_id):
                return dict(product)
        return None

    async def search_products(
        self,
        *,
        category_id: int | None,
        condition: str | None,
        max_price: Decimal | None,
        keywords: Iterable[str],
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        self.search_calls.append(
            {
                "category_id": category_id,
                "condition": condition,
                "max_price": max_price,
                "keywords": list(keywords),
            }
        )
        keyword_list = [str(keyword).lower() for keyword in keywords]
        result: list[dict[str, Any]] = []
        for row in self.products:
            if category_id is not None and row["category_id"] != category_id:
                continue
            if condition is not None and row["item_condition"] != condition:
                continue
            if max_price is not None and row["price"] > max_price:
                continue
            if keyword_list:
                searchable = f"{row['title']} {row['description']}".lower()
                if not any(keyword in searchable for keyword in keyword_list):
                    continue
            result.append(dict(row))
        return result[:limit]

    async def fetch_price_samples(
        self,
        *,
        category_id: int | None,
        condition: str | None,
        limit: int = 500,
    ) -> list[Decimal]:
        self.price_calls.append(
            {"category_id": category_id, "condition": condition, "limit": limit}
        )
        if self.price_samples is not None:
            return list(self.price_samples.get((category_id, condition), []))[:limit]
        return list(self.price_values[:limit])


class FakeSensitive:
    def __init__(self, words: Iterable[str] = ()) -> None:
        self.dfa = DfaFilter(words)

    def contains(self, text: str) -> bool:
        return self.dfa.contains(text)

    def replace(self, text: str) -> str:
        return self.dfa.replace(text)

    def snapshot(self) -> DfaFilter:
        return self.dfa

    async def start(self) -> None:
        pass

    async def stop(self) -> None:
        pass


class FakeContext:
    def __init__(self) -> None:
        self.store: dict[tuple[int, str], list[dict[str, str]]] = {}
        self.appended: list[tuple[str, str, str]] = []
        self.records: list[tuple[int, str, str, str]] = []
        self.closed = False

    async def load(self, user_id: int, conversation_id: object) -> list[dict[str, str]]:
        return [
            dict(message)
            for message in self.store.get((user_id, str(conversation_id)), [])
        ]

    async def append(
        self,
        user_id: int,
        conversation_id: object,
        question: str,
        answer: str,
    ) -> None:
        self.records.append((user_id, str(conversation_id), question, answer))
        self.appended.append((str(conversation_id), question, answer))
        messages = self.store.setdefault((user_id, str(conversation_id)), [])
        messages.extend(
            [
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ]
        )

    async def close(self) -> None:
        self.closed = True


class FakeLimiter:
    def __init__(self) -> None:
        self.user_ids: list[int] = []
        self.closed = False

    async def consume(self, user_id: int) -> None:
        self.user_ids.append(user_id)

    async def close(self) -> None:
        self.closed = True


class FakeLLM:
    def __init__(
        self,
        *,
        chat_results: list[str | BaseException] | None = None,
        stream_chunks: list[str] | None = None,
        stream_error: BaseException | None = None,
        first_token_delay: float = 0.0,
        stream_delay: float = 0.0,
    ) -> None:
        self.chat_results = list(chat_results or [])
        self.stream_chunks = list(stream_chunks or [])
        self.stream_error = stream_error
        self.first_token_delay = first_token_delay
        self.stream_delay = stream_delay
        self.chat_calls: list[list[dict[str, str]]] = []
        self.stream_calls: list[list[dict[str, str]]] = []

    async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        self.chat_calls.append(messages)
        if not self.chat_results:
            raise AssertionError("FakeLLM.chat 没有准备返回值")
        result = self.chat_results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result

    def stream_chat(self, messages: list[dict[str, str]], **kwargs: Any):
        self.stream_calls.append(messages)
        chunks = list(self.stream_chunks)
        error = self.stream_error

        async def generator():
            for index, chunk in enumerate(chunks):
                if index == 0 and self.first_token_delay:
                    await asyncio.sleep(self.first_token_delay)
                yield chunk
                if self.stream_delay:
                    await asyncio.sleep(self.stream_delay)
            if error is not None:
                raise error

        return generator()


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "llm_base_url": "http://stub",
        "llm_api_key": "",
        "llm_model": "stub",
        "llm_connect_timeout_seconds": 1,
        "llm_first_token_timeout_seconds": 1,
        "llm_read_timeout_seconds": 1,
        "llm_total_timeout_seconds": 2,
        "llm_copywriting_total_timeout_seconds": 2,
        "llm_negotiation_total_timeout_seconds": 2,
        "db_password": "test",
        "redis_url": "redis://127.0.0.1:6379/0",
        "jwt_secret": TEST_JWT_SECRET,
        "jwt_issuer": "",
        "rate_limit_per_minute": 1000,
        "daily_request_quota": 1000,
        "global_daily_request_quota": 1000,
        "sse_heartbeat_seconds": 0.2,
    }
    values.update(overrides)
    return Settings(**values)


def make_services(
    *,
    db: FakeDB | None = None,
    llm: Any = None,
    sensitive: FakeSensitive | None = None,
    context: FakeContext | None = None,
    settings: Settings | None = None,
    auth: Any = None,
    limiter: Any = None,
) -> Services:
    active_settings = settings or make_settings()
    return Services(
        settings=active_settings,
        db=db or FakeDB(),
        sensitive=sensitive or FakeSensitive(),
        context=context or FakeContext(),
        llm=llm or FakeLLM(),
        auth=auth or JwtAuthenticator(active_settings),
        limiter=limiter or FakeLimiter(),
    )


def stub_services(mode: str = "normal", *, db: FakeDB | None = None) -> tuple[Services, FakeDB, FakeContext]:
    settings = make_settings(llm_base_url="http://stub")
    fake_db = db or FakeDB()
    context = FakeContext()
    stub_app = create_stub_app(mode)
    transport = httpx.ASGITransport(app=stub_app)
    llm = LLMClient(settings, transport=transport)
    services = make_services(
        db=fake_db,
        llm=llm,
        context=context,
        settings=settings,
    )
    return services, fake_db, context


def client_for(
    services: Services,
    *,
    authenticated: bool = True,
    token: str | None = None,
    user_id: int = 1,
) -> TestClient:
    client = TestClient(create_app(services))
    if authenticated:
        client.headers.update(
            {"Authorization": f"Bearer {token or make_token(user_id=user_id)}"}
        )
    return client
