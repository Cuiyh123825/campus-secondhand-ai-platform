"""HTTP / SSE 测试客户端与 Allure 证据附件。"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any, Iterator

import requests

try:
    import allure
except Exception:  # pragma: no cover - 无 Allure 环境下仍可运行
    allure = None

from .redaction import redact_headers, redact_payload
from .sse import SSEEvent, parse_sse_lines

logger = logging.getLogger(__name__)
_MAX_ATTACH_LENGTH = 20_000


def _clip(text: str, limit: int = _MAX_ATTACH_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... (truncated, {len(text)} chars)"


def _json_text(value: Any) -> str:
    if isinstance(value, str):
        return _clip(value)
    return _clip(json.dumps(value, ensure_ascii=False, indent=2, default=str))


def _attach(name: str, payload: Any) -> None:
    if allure is None:
        return
    try:
        allure.attach(
            _json_text(payload),
            name=name,
            attachment_type=allure.attachment_type.TEXT,
        )
    except Exception:  # pragma: no cover - 附件失败不应破坏测试
        logger.debug("Allure attach failed", exc_info=True)


def _header_value(headers: dict[str, str], name: str) -> str | None:
    wanted = name.lower()
    for key, value in headers.items():
        if key.lower() == wanted:
            return value
    return None


@dataclass(frozen=True)
class ApiResponse:
    status_code: int
    headers: dict[str, str]
    text: str
    body: Any
    elapsed: float
    url: str

    @property
    def code(self) -> int | None:
        if isinstance(self.body, dict):
            value = self.body.get("code")
            return value if isinstance(value, int) else None
        return None

    @property
    def data(self) -> Any:
        if isinstance(self.body, dict):
            return self.body.get("data")
        return None

    def header(self, name: str) -> str | None:
        return _header_value(self.headers, name)

    def json(self) -> Any:
        return self.body


class SSEStream:
    """包装 requests 的流式响应；用完毕后通过上下文管理器关闭。"""

    def __init__(
        self,
        response: requests.Response,
        *,
        total_timeout: float | None = None,
        started_at: float | None = None,
        request_label: str = "",
    ) -> None:
        self.response = response
        self.total_timeout = total_timeout
        self.deadline = (
            (started_at if started_at is not None else time.monotonic()) + total_timeout
            if total_timeout is not None
            else None
        )
        self.request_label = request_label

    @property
    def status_code(self) -> int:
        return self.response.status_code

    @property
    def headers(self) -> dict[str, str]:
        return dict(self.response.headers)

    def header(self, name: str) -> str | None:
        return _header_value(self.headers, name)

    def events(self) -> Iterator[SSEEvent]:
        for event in parse_sse_lines(self.response.iter_lines(decode_unicode=True)):
            if self.deadline is not None and time.monotonic() > self.deadline:
                raise TimeoutError(
                    f"SSE total timeout exceeded for {self.request_label}"
                )
            yield event
        if self.deadline is not None and time.monotonic() > self.deadline:
            raise TimeoutError(f"SSE total timeout exceeded for {self.request_label}")

    def collect(self) -> list[SSEEvent]:
        events = list(self.events())
        _attach(
            f"SSE events [{self.request_label}]",
            [
                {"event": event.event, "data": event.data, "id": event.event_id}
                for event in events
            ],
        )
        return events

    def close(self) -> None:
        self.response.close()

    def __enter__(self) -> "SSEStream":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()


class APIClient:
    def __init__(
        self,
        base_url: str,
        *,
        timeout: tuple[float, float] = (5.0, 30.0),
        verify_ssl: bool = False,
        token: str | None = None,
        label: str = "api",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = (float(timeout[0]), float(timeout[1]))
        self.verify_ssl = verify_ssl
        self.token = token
        self.label = label
        self.session = requests.Session()

    def close(self) -> None:
        self.session.close()

    def set_token(self, token: str | None) -> None:
        self.token = token

    def _url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        return f"{self.base_url}/{path.lstrip('/')}"

    def _headers(self, headers: dict[str, str] | None) -> dict[str, str]:
        merged = {"Accept": "application/json"}
        if self.token:
            merged["Authorization"] = f"Bearer {self.token}"
        if headers:
            merged.update(headers)
        return merged

    def _attach_request(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        params: dict[str, Any] | None,
        json_body: Any,
    ) -> None:
        _attach(
            f"request {method} {url}",
            {
                "method": method,
                "url": url,
                "headers": redact_headers(headers),
                "params": redact_payload(params),
                "body": redact_payload(json_body),
            },
        )

    def _attach_response(
        self,
        method: str,
        url: str,
        response: requests.Response,
        elapsed: float,
        *,
        body: Any = None,
        text: str | None = None,
    ) -> None:
        payload = body if body is not None else text
        _attach(
            f"response {response.status_code} {method} {url}",
            {
                "status": response.status_code,
                "headers": redact_headers(dict(response.headers)),
                "body": redact_payload(payload),
                "elapsed_seconds": round(elapsed, 4),
            },
        )

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        headers: dict[str, str] | None = None,
        timeout: tuple[float, float] | float | None = None,
    ) -> ApiResponse:
        method = method.upper()
        url = self._url(path)
        request_headers = self._headers(headers)
        effective_timeout = timeout or self.timeout
        started = time.perf_counter()
        response = self.session.request(
            method,
            url,
            headers=request_headers,
            params=params,
            json=json_body,
            timeout=effective_timeout,
            verify=self.verify_ssl,
        )
        elapsed = time.perf_counter() - started
        text = response.text
        try:
            body = response.json()
        except ValueError:
            body = None
        self._attach_request(method, url, request_headers, params, json_body)
        self._attach_response(method, url, response, elapsed, body=body, text=text)
        logger.info("%s %s -> %s in %.3fs", method, path, response.status_code, elapsed)
        return ApiResponse(
            status_code=response.status_code,
            headers=dict(response.headers),
            text=text,
            body=body,
            elapsed=elapsed,
            url=url,
        )

    def get(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("POST", path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("PUT", path, **kwargs)

    def patch(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("PATCH", path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> ApiResponse:
        return self.request("DELETE", path, **kwargs)

    def stream_sse(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        headers: dict[str, str] | None = None,
        total_timeout: float | None = None,
        timeout: tuple[float, float] | float | None = None,
    ) -> SSEStream:
        method = method.upper()
        url = self._url(path)
        request_headers = self._headers(headers)
        request_headers.setdefault("Accept", "text/event-stream")
        started = time.perf_counter()
        response = self.session.request(
            method,
            url,
            headers=request_headers,
            params=params,
            json=json_body,
            timeout=timeout or self.timeout,
            verify=self.verify_ssl,
            stream=True,
        )
        if "text/event-stream" in response.headers.get("Content-Type", "").lower():
            response.encoding = response.encoding or "utf-8"
        self._attach_request(method, url, request_headers, params, json_body)
        self._attach_response(method, url, response, 0.0)
        return SSEStream(
            response,
            total_timeout=total_timeout,
            started_at=started,
            request_label=f"{method} {url}",
        )
