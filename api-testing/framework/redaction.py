"""日志和 Allure 附件使用的脱敏工具。"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

_REDACTED = "***"
_SENSITIVE_NAME = re.compile(
    r"(?:password|passwd|token|secret|api[_-]?key|authorization|cookie)",
    re.IGNORECASE,
)


def is_sensitive_name(name: str) -> bool:
    return bool(_SENSITIVE_NAME.search(name))


def redact_headers(headers: Mapping[str, str] | None) -> dict[str, str]:
    if not headers:
        return {}
    return {
        name: (_REDACTED if is_sensitive_name(name) else value)
        for name, value in headers.items()
    }


def redact_payload(value: Any) -> Any:
    """递归脱敏 JSON 结构中的密码、token 和 key 字段。"""

    if isinstance(value, Mapping):
        result: dict[Any, Any] = {}
        for key, item in value.items():
            if is_sensitive_name(str(key)):
                result[key] = _REDACTED
            else:
                result[key] = redact_payload(item)
        return result
    if isinstance(value, (list, tuple)):
        return [redact_payload(item) for item in value]
    return value
