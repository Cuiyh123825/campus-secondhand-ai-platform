from __future__ import annotations

import asyncio
import logging

from app.db import Database
from app.dfa import DfaFilter

logger = logging.getLogger(__name__)


class SensitiveWordService:
    """Loads the shared sensitive-word table and refreshes it periodically."""

    def __init__(self, db: Database, refresh_seconds: float = 60.0) -> None:
        self._db = db
        self._interval = max(0.01, float(refresh_seconds))
        self._filter = DfaFilter()
        self._task: asyncio.Task | None = None

    async def load(self) -> None:
        words = await self._db.fetch_sensitive_words()
        self._filter = DfaFilter(words)

    async def refresh(self) -> None:
        try:
            await self.load()
        except Exception:
            logger.warning("敏感词刷新失败，保留旧词库", exc_info=True)

    async def start(self) -> None:
        await self.load()
        self._task = asyncio.create_task(self._refresh_loop(), name="sensitive-word-refresh")

    async def _refresh_loop(self) -> None:
        while True:
            await asyncio.sleep(self._interval)
            await self.refresh()

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        try:
            await self._task
        except asyncio.CancelledError:
            pass
        finally:
            self._task = None

    def contains(self, text: str) -> bool:
        return self._filter.contains(text)

    def replace(self, text: str) -> str:
        return self._filter.replace(text)

    def snapshot(self) -> DfaFilter:
        return self._filter
