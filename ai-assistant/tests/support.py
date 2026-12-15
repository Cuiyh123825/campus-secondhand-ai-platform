from __future__ import annotations

from decimal import Decimal
from typing import Any, Iterable

import httpx
from fastapi.testclient import TestClient

from app.config import Settings
from app.dfa import DfaFilter
from app.llm import LLMClient
from app.main import Services, create_app
from tools.stub_llm import create_app as create_stub_app


class FakeDB:
    def __init__(
        self,
        products: list[dict[str, Any]] | None = None,
        price_values: list[Decimal] | None = None,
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
        self.price_values = price_values if price_values is not None else [
            Decimal("400"),
            Decimal("500"),
            Decimal("600"),
            Decimal("700"),
        ]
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
        self.history: list[dict[str, str]] = []
        self.appended: list[tuple[str, str, str]] = []
        self.closed = False

    async def load(self, conversation_id: object) -> list[dict[str, str]]:
        return [dict(message) for message in self.history]

    async def append(self, conversation_id: object, question: str, answer: str) -> None:
        self.appended.append((str(conversation_id), question, answer))
        self.history.extend(
            [
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ]
        )

    async def close(self) -> None:
        self.closed = True


class FakeLLM:
    def __init__(
        self,
        *,
        chat_results: list[str | BaseException] | None = None,
        stream_chunks: list[str] | None = None,
        stream_error: BaseException | None = None,
    ) -> None:
        self.chat_results = list(chat_results or [])
        self.stream_chunks = list(stream_chunks or [])
        self.stream_error = stream_error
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
            for chunk in chunks:
                yield chunk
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
        "db_password": "test",
        "redis_url": "redis://127.0.0.1:6379/0",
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
) -> Services:
    return Services(
        settings=settings or make_settings(),
        db=db or FakeDB(),
        sensitive=sensitive or FakeSensitive(),
        context=context or FakeContext(),
        llm=llm or FakeLLM(),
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


def client_for(services: Services) -> TestClient:
    return TestClient(create_app(services))
