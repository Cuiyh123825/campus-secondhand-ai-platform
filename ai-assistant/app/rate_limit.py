"""Per-user and global Redis request limits for the AI service.

Redis is an optional protection layer: if it is unreachable the AI service logs
a warning and fails open, because the database and model still provide their
own degradation paths. The global daily quota bounds the total model-call spend
when the number of distinct authenticated users grows.
"""

from __future__ import annotations

import logging
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import Settings
from app.errors import ApiError

logger = logging.getLogger(__name__)

_HIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
local ttl = redis.call('TTL', KEYS[1])
if ttl < 0 then
    ttl = tonumber(ARGV[1])
end
return {count, ttl}
"""

_RATE_WINDOW_SECONDS = 60
_QUOTA_WINDOW_SECONDS = 86400


class RequestLimiter:
    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self._rate_limit = max(0, int(settings.rate_limit_per_minute))
        self._daily_quota = max(0, int(settings.daily_request_quota))
        self._global_daily_quota = max(0, int(settings.global_daily_request_quota))
        self._client = client or Redis.from_url(settings.redis_url, decode_responses=True)

    async def consume(self, user_id: int) -> None:
        if self._rate_limit <= 0 and self._daily_quota <= 0 and self._global_daily_quota <= 0:
            return
        try:
            if self._rate_limit > 0:
                count, ttl = await self._hit(
                    f"ai:rate:{user_id}",
                    _RATE_WINDOW_SECONDS,
                )
                if count > self._rate_limit:
                    raise self._limited(
                        "请求过于频繁，请稍后重试",
                        ttl,
                        _RATE_WINDOW_SECONDS,
                    )
            if self._daily_quota > 0:
                count, ttl = await self._hit(
                    f"ai:quota:{user_id}",
                    _QUOTA_WINDOW_SECONDS,
                )
                if count > self._daily_quota:
                    raise self._limited(
                        "今日 AI 请求次数已用完，请明天再试",
                        ttl,
                        _QUOTA_WINDOW_SECONDS,
                    )
            if self._global_daily_quota > 0:
                count, ttl = await self._hit(
                    "ai:quota:global",
                    _QUOTA_WINDOW_SECONDS,
                )
                if count > self._global_daily_quota:
                    raise self._limited(
                        "今日 AI 服务请求总量已达上限，请明天再试",
                        ttl,
                        _QUOTA_WINDOW_SECONDS,
                    )
        except RedisError:
            logger.warning("限流 Redis 不可用，本轮放行", exc_info=True)

    async def _hit(self, key: str, window_seconds: int) -> tuple[int, int]:
        result = await self._client.eval(_HIT_SCRIPT, 1, key, str(window_seconds))
        if not isinstance(result, (list, tuple)) or len(result) < 2:
            raise RedisError("rate-limit script returned an invalid result")
        return int(result[0]), int(result[1])

    @staticmethod
    def _limited(message: str, ttl: int, fallback: int) -> ApiError:
        retry_after = max(1, ttl if ttl > 0 else fallback)
        return ApiError(
            42900,
            message,
            429,
            headers={"Retry-After": str(retry_after)},
        )

    async def close(self) -> None:
        await self._client.aclose()
