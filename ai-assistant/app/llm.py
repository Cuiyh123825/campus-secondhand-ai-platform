from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from app.config import Settings


class LLMError(Exception):
    """Upstream model failure that callers may degrade from."""


class LLMClient:
    """Minimal OpenAI-compatible chat client for DeepSeek and local stubs."""

    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings
        self._transport = transport

    @property
    def _url(self) -> str:
        return self._settings.llm_base_url.rstrip("/") + "/chat/completions"

    def _headers(self, *, stream: bool) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if stream:
            headers["Accept"] = "text/event-stream"
        api_key = self._settings.llm_api_key
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def _client(self) -> httpx.AsyncClient:
        timeout = httpx.Timeout(
            connect=self._settings.llm_connect_timeout_seconds,
            read=self._settings.llm_read_timeout_seconds,
            write=10.0,
            pool=5.0,
        )
        return httpx.AsyncClient(timeout=timeout, transport=self._transport)

    def _payload(self, messages: list[dict[str, str]], *, stream: bool, temperature: float) -> dict[str, Any]:
        return {
            "model": self._settings.llm_model,
            "messages": messages,
            "stream": stream,
            "temperature": temperature,
            "max_tokens": self._settings.llm_max_tokens,
        }

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        total_timeout: float,
        temperature: float = 0.2,
    ) -> str:
        payload = self._payload(messages, stream=False, temperature=temperature)
        try:
            async with asyncio.timeout(total_timeout):
                async with self._client() as client:
                    response = await client.post(
                        self._url,
                        json=payload,
                        headers=self._headers(stream=False),
                    )
                    response.raise_for_status()
                    data = response.json()
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise LLMError("模型响应超时") from exc
        except httpx.HTTPError as exc:
            raise LLMError("模型调用失败") from exc
        except ValueError as exc:
            raise LLMError("模型响应格式异常") from exc

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("模型响应格式异常") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMError("模型没有返回内容")
        return content

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        *,
        first_token_timeout: float,
        total_timeout: float,
        temperature: float = 0.4,
    ) -> AsyncIterator[str]:
        payload = self._payload(messages, stream=True, temperature=temperature)
        try:
            async with asyncio.timeout(total_timeout):
                async with self._client() as client:
                    async with client.stream(
                        "POST",
                        self._url,
                        json=payload,
                        headers=self._headers(stream=True),
                    ) as response:
                        if response.status_code >= 400:
                            await response.aread()
                            raise LLMError(f"模型调用失败：HTTP {response.status_code}")

                        iterator = response.aiter_lines()
                        data_lines: list[str] = []

                        async def read_event() -> str:
                            nonlocal data_lines
                            while True:
                                try:
                                    line = await anext(iterator)
                                except StopAsyncIteration:
                                    return "\x00EOF"
                                if line == "":
                                    if not data_lines:
                                        continue
                                    data = "\n".join(data_lines)
                                    data_lines = []
                                    return data
                                if line.startswith("data:"):
                                    data_lines.append(line[5:].lstrip())

                        try:
                            async with asyncio.timeout(first_token_timeout):
                                while True:
                                    event = await read_event()
                                    if event == "\x00EOF":
                                        raise LLMError("模型流意外结束")
                                    if event == "[DONE]":
                                        raise LLMError("模型没有返回内容")
                                    content = self._extract_delta(event)
                                    if content:
                                        first_content = content
                                        break
                        except TimeoutError as exc:
                            raise LLMError("模型首字超时") from exc

                        yield first_content
                        while True:
                            event = await read_event()
                            if event == "\x00EOF":
                                raise LLMError("模型流意外结束")
                            if event == "[DONE]":
                                return
                            content = self._extract_delta(event)
                            if content:
                                yield content
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise LLMError("模型响应超时") from exc
        except httpx.HTTPError as exc:
            raise LLMError("模型调用失败") from exc

    @staticmethod
    def _extract_delta(event: str) -> str:
        if not event or event == "[DONE]":
            return ""
        try:
            data = json.loads(event)
        except json.JSONDecodeError:
            return ""
        if not isinstance(data, dict):
            return ""
        if data.get("error"):
            raise LLMError("模型返回错误")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            return ""
        first = choices[0]
        if not isinstance(first, dict):
            return ""
        delta = first.get("delta")
        if not isinstance(delta, dict):
            return ""
        content = delta.get("content")
        return content if isinstance(content, str) else ""
