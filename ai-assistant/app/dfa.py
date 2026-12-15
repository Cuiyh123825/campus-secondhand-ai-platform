from __future__ import annotations

from collections.abc import Iterable

_END = None


class DfaFilter:
    """Small in-memory DFA for sensitive-word detection and replacement."""

    def __init__(self, words: Iterable[str] = ()) -> None:
        self._root: dict = {}
        self._max_len = 0
        for raw in words:
            word = raw.strip()
            if not word:
                continue
            node = self._root
            for char in word:
                node = node.setdefault(char, {})
            node[_END] = True
            self._max_len = max(self._max_len, len(word))

    @property
    def max_len(self) -> int:
        return self._max_len

    def _longest_match_at(self, text: str, start: int) -> int:
        if self._max_len == 0:
            return -1
        node = self._root
        end = -1
        limit = min(len(text), start + self._max_len)
        for index in range(start, limit):
            node = node.get(text[index])
            if node is None:
                break
            if node.get(_END):
                end = index + 1
        return end

    def contains(self, text: str) -> bool:
        if not text or not self._root:
            return False
        for start in range(len(text)):
            if self._longest_match_at(text, start) != -1:
                return True
        return False

    def replace(self, text: str, replacement: str = "***") -> str:
        if not text or not self._root:
            return text
        output: list[str] = []
        index = 0
        while index < len(text):
            end = self._longest_match_at(text, index)
            if end == -1:
                output.append(text[index])
                index += 1
            else:
                output.append(replacement)
                index = end
        return "".join(output)


class StreamingFilter:
    """Applies a DFA snapshot while retaining a potentially split suffix."""

    def __init__(self, dfa: DfaFilter, replacement: str = "***") -> None:
        self._dfa = dfa
        self._replacement = replacement
        self._buffer = ""

    def _find_first_match_before(self, limit: int) -> tuple[int, int] | None:
        for start in range(limit):
            end = self._dfa._longest_match_at(self._buffer, start)
            if end != -1:
                return start, end
        return None

    def feed(self, chunk: str) -> str:
        if not chunk:
            return ""
        if self._dfa.max_len <= 0:
            return chunk
        self._buffer += chunk
        output: list[str] = []
        while True:
            safe = len(self._buffer) - (self._dfa.max_len - 1)
            if safe <= 0:
                break
            match = self._find_first_match_before(safe)
            if match is None:
                output.append(self._buffer[:safe])
                self._buffer = self._buffer[safe:]
                break
            start, end = match
            output.append(self._buffer[:start])
            output.append(self._replacement)
            self._buffer = self._buffer[end:]
        return "".join(output)

    def flush(self) -> str:
        if not self._buffer:
            return ""
        output = self._dfa.replace(self._buffer, self._replacement)
        self._buffer = ""
        return output
