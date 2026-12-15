from pathlib import Path

import pytest

from framework import ConfigError, load_config

BASE_YAML = """
default:
  market_base_url: "${TEST_MARKET_BASE_URL:-http://127.0.0.1:8080}"
  ai_base_url: "${TEST_AI_BASE_URL:-http://127.0.0.1:8000}"
  db:
    host: "${TEST_DB_HOST:-127.0.0.1}"
    port: "${TEST_DB_PORT:-3306}"
    user: "${TEST_DB_USER:-campus_test}"
    password: "${TEST_DB_PASSWORD:-}"
    name: "${TEST_DB_NAME:-campus_market_it}"
  http:
    connect_timeout: 5
    read_timeout: 30
    verify_ssl: false
server:
  http:
    read_timeout: 60
"""


def write_config(tmp_path: Path, text: str = BASE_YAML) -> Path:
    path = tmp_path / "env.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_default_with_fallbacks(tmp_path: Path) -> None:
    config = load_config(path=write_config(tmp_path), environ={})

    assert config.env == "default"
    assert config.market_base_url == "http://127.0.0.1:8080"
    assert config.ai_base_url == "http://127.0.0.1:8000"
    assert config.db.name == "campus_market_it"
    assert config.db.password == ""
    assert config.http.read_timeout == 30


def test_environment_selection_deep_merges(tmp_path: Path) -> None:
    config = load_config(env="server", path=write_config(tmp_path), environ={})

    assert config.env == "server"
    assert config.http.read_timeout == 60
    assert config.http.connect_timeout == 5
    assert config.market_base_url == "http://127.0.0.1:8080"


def test_environment_variables_override_defaults(tmp_path: Path) -> None:
    env = {
        "TEST_MARKET_BASE_URL": "http://10.0.0.8:8080",
        "TEST_DB_HOST": "10.0.0.9",
        "TEST_DB_PORT": "3307",
        "TEST_DB_PASSWORD": "secret",
    }
    config = load_config(path=write_config(tmp_path), environ=env)

    assert config.market_base_url == "http://10.0.0.8:8080"
    assert config.db.host == "10.0.0.9"
    assert config.db.port == 3307
    assert config.db.password == "secret"


def test_unknown_environment_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="未知环境"):
        load_config(env="nope", path=write_config(tmp_path))


def test_missing_required_field_is_rejected(tmp_path: Path) -> None:
    bad = BASE_YAML.replace('    name: "${TEST_DB_NAME:-campus_market_it}"\n', "")
    with pytest.raises(ConfigError, match="db.name"):
        load_config(path=write_config(tmp_path, bad))


def test_environment_can_be_selected_from_os(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_TEST_ENV", "server")
    config = load_config(path=write_config(tmp_path))
    assert config.env == "server"
