from __future__ import annotations

import asyncio
from datetime import timedelta
from uuid import uuid4

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.auth import JwtAuthenticator
from app.errors import ApiError
from app.rate_limit import RequestLimiter
from tests.support import (
    FakeContext,
    FakeLLM,
    client_for,
    make_services,
    make_settings,
    make_token,
)

COPYWRITING_BODY = {
    "name": "自行车",
    "condition": "LIKE_NEW",
    "purchasePrice": 800,
    "categoryId": 1,
    "keywords": "通勤",
}
GUIDE_BODY = {"question": "九成新自行车", "stream": False}
PRICE_BODY = {
    "categoryId": 1,
    "condition": "LIKE_NEW",
    "title": "自行车",
    "description": "适合校内通勤",
    "purchasePrice": 800,
}


def test_health_is_public() -> None:
    with client_for(make_services(), authenticated=False) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["code"] == 0


def test_ai_routes_require_a_bearer_token() -> None:
    with client_for(make_services(), authenticated=False) as client:
        for path, body in (
            ("/api/ai/copywriting", COPYWRITING_BODY),
            ("/api/ai/guide", GUIDE_BODY),
            ("/api/ai/price-advice", PRICE_BODY),
        ):
            response = client.post(path, json=body)
            assert response.status_code == 401
            assert response.json()["code"] == 40100
            assert response.headers["www-authenticate"] == "Bearer"


def test_expired_and_wrong_signature_tokens_are_rejected() -> None:
    for token in (
        make_token(expires_delta=timedelta(seconds=-1)),
        make_token(secret="x" * 32),
    ):
        with client_for(make_services(), token=token) as client:
            response = client.post("/api/ai/copywriting", json=COPYWRITING_BODY)
        assert response.status_code == 401
        assert response.json()["code"] == 40100


def test_issuer_is_checked_when_configured() -> None:
    settings = make_settings(jwt_issuer="campus-market")
    services = make_services(
        settings=settings,
        auth=JwtAuthenticator(settings),
        llm=FakeLLM(
            chat_results=["参考价约 475-625 元，中位价约 550 元。"],
        ),
    )
    with client_for(services, token=make_token(issuer="campus-market")) as client:
        accepted = client.post("/api/ai/price-advice", json=PRICE_BODY)
    with client_for(services, token=make_token(issuer="another-issuer")) as client:
        rejected = client.post("/api/ai/price-advice", json=PRICE_BODY)
    assert accepted.status_code == 200
    assert rejected.status_code == 401


class StubRedis:
    def __init__(self, replies: dict[str, object]) -> None:
        self.replies = replies
        self.calls: list[tuple[str, str]] = []

    async def eval(self, _script: str, _numkeys: int, key: str, window: str) -> object:
        self.calls.append((key, window))
        reply = self.replies[key]
        if isinstance(reply, BaseException):
            raise reply
        return reply

    async def aclose(self) -> None:
        pass


def test_request_limiter_uses_per_user_keys_and_retry_after() -> None:
    redis = StubRedis({"ai:rate:7": (3, 12)})
    limiter = RequestLimiter(
        make_settings(rate_limit_per_minute=2, daily_request_quota=5),
        client=redis,
    )
    with pytest.raises(ApiError) as exc_info:
        asyncio.run(limiter.consume(7))
    assert exc_info.value.http_status == 429
    assert exc_info.value.code == 42900
    assert exc_info.value.headers == {"Retry-After": "12"}
    assert redis.calls == [("ai:rate:7", "60")]


def test_request_limiter_enforces_daily_quota() -> None:
    redis = StubRedis({"ai:rate:7": (1, 60), "ai:quota:7": (6, 321)})
    limiter = RequestLimiter(
        make_settings(rate_limit_per_minute=5, daily_request_quota=5),
        client=redis,
    )
    with pytest.raises(ApiError) as exc_info:
        asyncio.run(limiter.consume(7))
    assert exc_info.value.http_status == 429
    assert exc_info.value.headers == {"Retry-After": "321"}
    assert redis.calls == [("ai:rate:7", "60"), ("ai:quota:7", "86400")]


def test_request_limiter_enforces_global_daily_quota() -> None:
    redis = StubRedis(
        {
            "ai:rate:7": (1, 60),
            "ai:quota:7": (1, 86400),
            "ai:quota:global": (2001, 4321),
        }
    )
    limiter = RequestLimiter(
        make_settings(
            rate_limit_per_minute=5,
            daily_request_quota=5,
            global_daily_request_quota=2000,
        ),
        client=redis,
    )
    with pytest.raises(ApiError) as exc_info:
        asyncio.run(limiter.consume(7))
    assert exc_info.value.http_status == 429
    assert exc_info.value.code == 42900
    assert exc_info.value.headers == {"Retry-After": "4321"}
    assert redis.calls == [
        ("ai:rate:7", "60"),
        ("ai:quota:7", "86400"),
        ("ai:quota:global", "86400"),
    ]


def test_request_limiter_fails_open_when_redis_is_down() -> None:
    redis = StubRedis({"ai:rate:7": RedisConnectionError("down")})
    limiter = RequestLimiter(make_settings(), client=redis)
    asyncio.run(limiter.consume(7))


class RejectingLimiter:
    async def consume(self, _user_id: int) -> None:
        raise ApiError(
            42900,
            "请求过于频繁，请稍后重试",
            429,
            headers={"Retry-After": "9"},
        )

    async def close(self) -> None:
        pass


def test_api_rate_limit_returns_429_with_retry_after() -> None:
    services = make_services(limiter=RejectingLimiter())
    with client_for(services) as client:
        response = client.post("/api/ai/guide", json=GUIDE_BODY)
    assert response.status_code == 429
    assert response.json()["code"] == 42900
    assert response.headers["retry-after"] == "9"


def test_context_is_isolated_by_authenticated_user() -> None:
    conversation_id = str(uuid4())
    context = FakeContext()
    llm = FakeLLM(chat_results=["用户一的第一次回答", "用户二的回答", "用户一的第二次回答"])
    services = make_services(context=context, llm=llm)

    with client_for(services, token=make_token(user_id=1)) as user_one:
        first = user_one.post(
            "/api/ai/guide",
            json={
                "question": "九成新自行车",
                "conversationId": conversation_id,
                "stream": False,
            },
        )
    with client_for(services, token=make_token(user_id=2)) as user_two:
        second = user_two.post(
            "/api/ai/guide",
            json={
                "question": "九成新自行车",
                "conversationId": conversation_id,
                "stream": False,
            },
        )
    with client_for(services, token=make_token(user_id=1)) as user_one:
        third = user_one.post(
            "/api/ai/guide",
            json={
                "question": "九成新自行车",
                "conversationId": conversation_id,
                "stream": False,
            },
        )

    assert first.status_code == second.status_code == third.status_code == 200
    assert len(llm.chat_calls) == 3
    user_two_prompt = "\n".join(message["content"] for message in llm.chat_calls[1])
    user_one_second_prompt = "\n".join(message["content"] for message in llm.chat_calls[2])
    assert "用户一的第一次回答" not in user_two_prompt
    assert "用户一的第一次回答" in user_one_second_prompt
    assert (1, conversation_id) in context.store
    assert (2, conversation_id) in context.store
