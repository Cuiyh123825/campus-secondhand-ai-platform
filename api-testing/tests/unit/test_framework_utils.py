from framework import (
    DBClient,
    DBConfig,
    DBGuardError,
    parse_sse_lines,
    redact_headers,
    redact_payload,
)
from framework.sse import SSEEvent


def test_parse_sse_lines_handles_comments_multiline_and_crlf() -> None:
    lines = [
        ": keep-alive\r\n",
        "event: meta\r\n",
        "data: {\"a\": 1}\r\n",
        "\r\n",
        "id: 7\n",
        "data: line one\n",
        "data: line two\n",
        "\n",
    ]

    events = list(parse_sse_lines(lines))

    assert events == [
        SSEEvent(event="meta", data='{"a": 1}'),
        SSEEvent(event="message", data="line one\nline two", event_id="7"),
    ]


def test_redaction_masks_headers_and_nested_secret_fields() -> None:
    headers = {
        "Authorization": "Bearer secret",
        "Content-Type": "application/json",
        "X-API-Key": "key",
    }
    assert redact_headers(headers) == {
        "Authorization": "***",
        "Content-Type": "application/json",
        "X-API-Key": "***",
    }

    payload = {
        "username": "alice",
        "password": "p@ss",
        "nested": {"access_token": "t", "safe": 1},
        "items": [{"api_key": "k", "name": "book"}],
    }
    assert redact_payload(payload) == {
        "username": "alice",
        "password": "***",
        "nested": {"access_token": "***", "safe": 1},
        "items": [{"api_key": "***", "name": "book"}],
    }


def test_db_client_refuses_demo_database_before_connecting() -> None:
    client = DBClient(
        DBConfig(
            host="127.0.0.1",
            port=3306,
            user="tester",
            password="not-used",
            name="campus_market",
        )
    )
    try:
        client.connect()
    except DBGuardError as exc:
        assert "campus_market_it" in str(exc)
    else:  # pragma: no cover - 守卫失效时才会到这里
        raise AssertionError("DBClient 应拒绝非测试库")
