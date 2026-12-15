from __future__ import annotations

import json
import logging
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

_MAX_MESSAGES = 6
_MAX_MESSAGE_CHARS = 1000
_MAX_TOTAL_CHARS = 4000
_TTL_SECONDS = 1800


class ConversationContext:
    """Best-effort recent conversation memory backed by Redis."""

    def __init__(self, redis_url: str) -> None:
        self._client = Redis.from_url(redis_url, decode_responses=True)

    @staticmethod
    def _key(conversation_id: object) -> str:
        return f"ai:guide:context:{conversation_id}"

    async def _read(self, conversation_id: object) -> list[dict[str, str]]:
        raw = await self._client.get(self._key(conversation_id))
        if not raw:
            return []
        try:
            decoded = json.loads(raw)
        except json.JSONDecodeError:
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

    async def load(self, conversation_id: object) -> list[dict[str, str]]:
        try:
            return _trim(await self._read(conversation_id))
        except RedisError:
            logger.warning("读取对话上下文失败，按无上下文处理")
            return []

    async def append(self, conversation_id: object, question: str, answer: str) -> None:
        try:
            messages = await self._read(conversation_id)
            messages.extend(
                [
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": answer},
                ]
            )
            messages = _trim(messages)
            await self._client.set(
                self._key(conversation_id),
                json.dumps(messages, ensure_ascii=False),
                ex=_TTL_SECONDS,
            )
        except RedisError:
            logger.warning("写入对话上下文失败，本轮回答不受影响")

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
