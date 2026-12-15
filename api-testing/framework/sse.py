"""Server-Sent Events 解析工具。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Iterator


@dataclass(frozen=True)
class SSEEvent:
    event: str
    data: str
    event_id: str | None = None


def parse_sse_lines(lines: Iterable[str]) -> Iterator[SSEEvent]:
    """把 SSE 行流解析为事件；一个空行结束当前事件。"""

    event = "message"
    data_lines: list[str] = []
    event_id: str | None = None

    for raw in lines:
        line = raw.rstrip("\r\n")
        if line == "":
            if data_lines:
                yield SSEEvent(
                    event=event,
                    data="\n".join(data_lines),
                    event_id=event_id,
                )
            event = "message"
            data_lines = []
            event_id = None
            continue

        if line.startswith(":"):
            continue

        field, separator, value = line.partition(":")
        if separator and value.startswith(" "):
            value = value[1:]

        if field == "event":
            event = value or "message"
        elif field == "data":
            data_lines.append(value)
        elif field == "id":
            event_id = value
        # retry 字段和未知字段按 SSE 规范忽略。

    if data_lines:
        yield SSEEvent(event=event, data="\n".join(data_lines), event_id=event_id)
