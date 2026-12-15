from __future__ import annotations

import asyncio

from app.context import _MAX_TOTAL_CHARS, _trim
from app.sensitive import SensitiveWordService
from tests.support import FakeDB


class WordDB(FakeDB):
    def __init__(self, words: list[str]) -> None:
        super().__init__()
        self.words = list(words)
        self.fail = False
        self.calls = 0

    async def fetch_sensitive_words(self) -> list[str]:
        self.calls += 1
        if self.fail:
            raise RuntimeError("database unavailable")
        return list(self.words)


def test_sensitive_service_loads_refreshes_and_retains_on_failure() -> None:
    async def run() -> None:
        db = WordDB(["代考"])
        service = SensitiveWordService(db, refresh_seconds=60)
        await service.load()
        assert service.contains("代考")

        db.words = ["新词"]
        await service.refresh()
        assert service.contains("新词")
        assert not service.contains("代考")

        db.fail = True
        await service.refresh()
        assert service.contains("新词")
        assert not service.contains("代考")

    asyncio.run(run())


def test_sensitive_service_start_stop() -> None:
    async def run() -> None:
        service = SensitiveWordService(WordDB(["代考"]), refresh_seconds=0.01)
        await service.start()
        assert service.contains("代考")
        await service.stop()
        assert service._task is None

    asyncio.run(run())


def test_context_trim_keeps_recent_complete_turns_within_limits() -> None:
    messages: list[dict[str, str]] = []
    for index in range(4):
        messages.append({"role": "user", "content": f"问题{index}" * 500})
        messages.append({"role": "assistant", "content": f"回答{index}" * 500})

    trimmed = _trim(messages)

    assert len(trimmed) == 4
    assert trimmed[0]["role"] == "user"
    assert trimmed[-1]["role"] == "assistant"
    assert sum(len(message["content"]) for message in trimmed) <= _MAX_TOTAL_CHARS
    assert trimmed[-1]["content"].startswith("回答3")


def test_context_trim_truncates_individual_messages() -> None:
    trimmed = _trim(
        [
            {"role": "user", "content": "x" * 1500},
            {"role": "assistant", "content": "y" * 1500},
        ]
    )
    assert len(trimmed) == 2
    assert all(len(message["content"]) == 1000 for message in trimmed)
