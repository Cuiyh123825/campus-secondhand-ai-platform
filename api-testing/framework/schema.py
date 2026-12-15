"""JSON Schema 契约校验。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker


class SchemaValidator:
    def __init__(self, schema_dir: Path | None = None) -> None:
        self.schema_dir = schema_dir or Path(__file__).resolve().parents[1] / "schemas"
        self._cache: dict[str, dict[str, Any]] = {}

    def schema_path(self, name: str) -> Path:
        filename = name if name.endswith(".json") else f"{name}.schema.json"
        path = self.schema_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Schema 不存在: {path}")
        return path

    def load(self, name: str) -> dict[str, Any]:
        if name not in self._cache:
            self._cache[name] = json.loads(
                self.schema_path(name).read_text(encoding="utf-8")
            )
        return self._cache[name]

    def validate(self, data: Any, name: str) -> None:
        validator = Draft202012Validator(
            self.load(name),
            format_checker=FormatChecker(),
        )
        errors = sorted(
            validator.iter_errors(data),
            key=lambda error: [str(part) for part in error.absolute_path],
        )
        if errors:
            details = []
            for error in errors[:10]:
                location = "/".join(str(part) for part in error.absolute_path) or "<root>"
                details.append(f"{location}: {error.message}")
            raise AssertionError(
                f"JSON Schema 校验失败 [{name}]:\n" + "\n".join(details)
            )
