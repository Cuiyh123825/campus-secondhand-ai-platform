from __future__ import annotations

import json
import logging
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError, WatchError

logger = logging.getLogger(__name__)

_MAX_MESSAGES = 6
_MAX_MESSAGE_CHARS = 1000
_MAX_TOTAL_CHARS = 4000
_TTL_SECONDS = 1800
_WRITE_RETRIES = 5


class ConversationContext:
    """Best-effort recent conversation memory backed by Redis.

    The key includes the authenticated user id, so a guessed conversation id
    can never read another user's history.  Appends use WATCH/MULTI to avoid
    losing a turn when two requests for the same conversation overlap.
    """

    def __init__(self, redis_url: str, client: Any | None = None) -> None:
        self._client = client or Redis.from_url(redis_url, decode_responses=True)

    @staticmethod
    def _key(user_id: int, conversation_id: object) -> str:
        return f"ai:guide:context:{user_id}:{conversation_id}"

    @staticmethod
    def _decode(raw: Any) -> list[dict[str, str]]:
        if not raw:
            return []
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8", errors="ignore")
        try:
            decoded = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return []
        if not isinstance(decoded, list):
            return []
        messages: list[dict[str, str]] = []
        for item in decoded:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role in {"user", "assistant"} and isinstance(content, str):
                messages.append({"role": role, "content": content})
        return messages

    async def _read(self, user_id: int, conversation_id: object) -> list[dict[str, str]]:
        raw = await self._client.get(self._key(user_id, conversation_id))
        return self._decode(raw)

    async def load(self, user_id: int, conversation_id: object) -> list[dict[str, str]]:
        try:
            return _trim(await self._read(user_id, conversation_id))
        except RedisError:
            logger.warning("读取对话上下文失败，按无上下文处理")
            return []

    async def append(
        self,
        user_id: int,
        conversation_id: object,
        question: str,
        answer: str,
    ) -> None:
        key = self._key(user_id, conversation_id)
        for _ in range(_WRITE_RETRIES):
            try:
                async with self._client.pipeline(transaction=True) as pipe:
                    await pipe.watch(key)
                    raw = await pipe.get(key)
                    messages = self._decode(raw)
                    messages.extend(
                        [
                            {"role": "user", "content": question},
                            {"role": "assistant", "content": answer},
                        ]
                    )
                    messages = _trim(messages)
                    pipe.multi()
                    pipe.set(
                        key,
                        json.dumps(messages, ensure_ascii=False),
                        ex=_TTL_SECONDS,
                    )
                    await pipe.execute()
                    return
            except WatchError:
                continue
            except RedisError:
                logger.warning("写入对话上下文失败，本轮回答不受影响")
                return
        logger.warning("对话上下文写入冲突重试耗尽，本轮回答不受影响")

    async def close(self) -> None:
        await self._client.aclose()


def _trim(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    cleaned = [
        {"role": message["role"], "content": message["content"][:_MAX_MESSAGE_CHARS]}
        for message in messages
        if message.get("role") in {"user", "assistant"} and isinstance(message.get("content"), str)
    ]
    cleaned = cleaned[-_MAX_MESSAGES:]
    if len(cleaned) % 2:
        cleaned = cleaned[1:]
    while len(cleaned) >= 2 and sum(len(message["content"]) for message in cleaned) > _MAX_TOTAL_CHARS:
        cleaned = cleaned[2:]
    return cleaned
