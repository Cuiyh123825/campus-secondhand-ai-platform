"""YAML 测试数据加载工具。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def load_yaml(name: str, path: Path | None = None) -> Any:
    """加载 data 目录下的 YAML 文件，也允许显式指定路径。"""

    file_path = path
    if file_path is None:
        filename = name if name.endswith(".yaml") else f"{name}.yaml"
        file_path = _DATA_DIR / filename
    data = yaml.safe_load(file_path.read_text(encoding="utf-8"))
    return {} if data is None else data
