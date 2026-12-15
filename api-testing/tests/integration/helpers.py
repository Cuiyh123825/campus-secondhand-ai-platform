from __future__ import annotations

import json
from typing import Any

from framework import ApiResponse, SchemaValidator, SSEEvent


def assert_ok(
    response: ApiResponse,
    validator: SchemaValidator,
    schema: str,
) -> ApiResponse:
    assert response.status_code == 200, response.text
    assert response.body is not None, "响应不是 JSON"
    assert isinstance(response.body, dict), response.text
    assert response.body.get("code") == 0, response.text
    validator.validate(response.body, schema)
    return response


def assert_error(
    response: ApiResponse,
    validator: SchemaValidator,
    expected_status: int,
    expected_code: int,
) -> ApiResponse:
    assert response.status_code == expected_status, response.text
    assert response.body is not None, "响应不是 JSON"
    assert isinstance(response.body, dict), response.text
    assert response.body.get("code") == expected_code, response.text
    validator.validate(response.body, "error")
    return response


def event_payloads(events: list[SSEEvent]) -> list[tuple[str, Any]]:
    result: list[tuple[str, Any]] = []
    for event in events:
        data = json.loads(event.data)
        result.append((event.event, data))
    return result


def event_names(events: list[SSEEvent]) -> list[str]:
    return [event.event for event in events]
