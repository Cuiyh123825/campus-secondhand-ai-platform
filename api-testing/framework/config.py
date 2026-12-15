"""多环境 YAML 配置加载器。

配置来源优先级（低到高）：default 环境 -> 所选环境覆盖 -> 环境变量插值。
环境变量插值支持 `${VAR}` 和 `${VAR:-default}` 两种形式。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import yaml

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "env.yaml"


class ConfigError(RuntimeError):
    """配置缺失或不合法。"""


@dataclass(frozen=True)
class DBConfig:
    host: str
    port: int
    user: str
    password: str
    name: str


@dataclass(frozen=True)
class HTTPConfig:
    connect_timeout: float
    read_timeout: float
    verify_ssl: bool


@dataclass(frozen=True)
class AppConfig:
    env: str
    market_base_url: str
    ai_base_url: str
    stub_base_url: str
    admin_username: str
    admin_password: str
    db: DBConfig
    http: HTTPConfig


def _expand(value: Any, environ: Mapping[str, str]) -> Any:
    if isinstance(value, str):
        return _ENV_PATTERN.sub(
            lambda match: environ.get(match.group(1), match.group(2) or ""),
            value,
        )
    if isinstance(value, list):
        return [_expand(item, environ) for item in value]
    if isinstance(value, dict):
        return {key: _expand(item, environ) for key, item in value.items()}
    return value


def _deep_merge(base: dict[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _required(mapping: Mapping[str, Any], key: str, section: str) -> Any:
    if key not in mapping or mapping[key] in (None, ""):
        raise ConfigError(f"缺少配置项: {section}.{key}" if section else f"缺少配置项: {key}")
    return mapping[key]


def load_config(
    env: str | None = None,
    path: str | Path | None = None,
    environ: Mapping[str, str] | None = None,
) -> AppConfig:
    """加载并校验配置。``environ`` 用于测试注入环境变量。"""

    selected = env or os.environ.get("API_TEST_ENV", "default")
    config_path = Path(path) if path else _DEFAULT_CONFIG_PATH

    try:
        raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"配置文件不存在: {config_path}") from exc
    if not isinstance(raw, dict):
        raise ConfigError(f"配置文件内容必须是映射: {config_path}")

    if "default" not in raw:
        raise ConfigError("配置文件缺少 default 环境")
    if selected != "default" and selected not in raw:
        raise ConfigError(f"未知环境: {selected}")

    merged = _deep_merge(raw["default"], raw.get(selected, {}))
    merged = _expand(merged, os.environ if environ is None else environ)

    db_raw = _required(merged, "db", "")
    if not isinstance(db_raw, dict):
        raise ConfigError("配置 db 必须是映射")
    http_raw = merged.get("http", {})
    if not isinstance(http_raw, dict):
        raise ConfigError("配置 http 必须是映射")

    try:
        port = int(_required(db_raw, "port", "db"))
        connect_timeout = float(http_raw.get("connect_timeout", 5))
        read_timeout = float(http_raw.get("read_timeout", 30))
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"配置类型错误: {exc}") from exc

    verify_ssl = http_raw.get("verify_ssl", False)
    if not isinstance(verify_ssl, bool):
        raise ConfigError("配置 http.verify_ssl 必须是布尔值")

    return AppConfig(
        env=selected,
        market_base_url=str(_required(merged, "market_base_url", "")).rstrip("/"),
        ai_base_url=str(_required(merged, "ai_base_url", "")).rstrip("/"),
        stub_base_url=str(merged.get("stub_base_url", "http://127.0.0.1:9000")).rstrip("/"),
        admin_username=str(merged.get("admin_username", "")),
        admin_password=str(merged.get("admin_password", "")),
        db=DBConfig(
            host=str(_required(db_raw, "host", "db")),
            port=port,
            user=str(_required(db_raw, "user", "db")),
            password=str(db_raw.get("password", "")),
            name=str(_required(db_raw, "name", "db")),
        ),
        http=HTTPConfig(
            connect_timeout=connect_timeout,
            read_timeout=read_timeout,
            verify_ssl=verify_ssl,
        ),
    )
