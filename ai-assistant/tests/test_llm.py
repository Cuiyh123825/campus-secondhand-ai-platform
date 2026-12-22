from __future__ import annotations

import asyncio
import json

import httpx

from app.llm import LLMClient
from tests.support import make_settings


def test_chat_and_stream_requests_include_configured_max_tokens() -> None:
    payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        payloads.append(payload)
        if payload["stream"]:
            content = (
                'data: {"choices":[{"delta":{"content":"推荐"}}]}\n\n'
                "data: [DONE]\n\n"
            )
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=content.encode(),
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "好的"}}]},
        )

    settings = make_settings(llm_max_tokens=321)
    client = LLMClient(settings, transport=httpx.MockTransport(handler))

    async def run() -> tuple[str, list[str]]:
        chat = await client.chat(
            [{"role": "user", "content": "你好"}],
            total_timeout=2,
        )
        chunks = [
            chunk
            async for chunk in client.stream_chat(
                [{"role": "user", "content": "你好"}],
                first_token_timeout=2,
                total_timeout=2,
            )
        ]
        return chat, chunks

    chat, chunks = asyncio.run(run())
    assert chat == "好的"
    assert chunks == ["推荐"]
    assert [payload["max_tokens"] for payload in payloads] == [321, 321]
    assert all(payload["model"] == "stub" for payload in payloads)
