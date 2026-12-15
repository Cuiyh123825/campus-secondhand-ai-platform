from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

import pytest

from framework import ConfigError, load_config

BASE_YAML = """
default:
  market_base_url: "${TEST_MARKET_BASE_URL:-http://127.0.0.1:8080}"
  ai_base_url: "${TEST_AI_BASE_URL:-http://127.0.0.1:8000}"
  stub_base_url: "${TEST_STUB_BASE_URL:-http://127.0.0.1:9000}"
  admin_username: "${ADMIN_USERNAME:-admin}"
  admin_password: "${ADMIN_PASSWORD:-}"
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


@pytest.fixture
def make_config() -> Callable[[str], Path]:
    """在测试目录内写临时配置，避免 Windows 临时目录 ACL 影响。"""

    created: list[Path] = []

    def _make(text: str = BASE_YAML) -> Path:
        path = Path(__file__).resolve().parent / f".config-case-{uuid4().hex}.yaml"
        path.write_text(text, encoding="utf-8")
        created.append(path)
        return path

    yield _make
    for path in created:
        path.unlink(missing_ok=True)


def test_load_default_with_fallbacks(make_config: Callable[[str], Path]) -> None:
    config = load_config(path=make_config(), environ={})

    assert config.env == "default"
    assert config.market_base_url == "http://127.0.0.1:8080"
    assert config.ai_base_url == "http://127.0.0.1:8000"
    assert config.stub_base_url == "http://127.0.0.1:9000"
    assert config.admin_username == "admin"
    assert config.admin_password == ""
    assert config.db.name == "campus_market_it"
    assert config.db.password == ""
    assert config.http.read_timeout == 30


def test_environment_selection_deep_merges(make_config: Callable[[str], Path]) -> None:
    config = load_config(env="server", path=make_config(), environ={})

    assert config.env == "server"
    assert config.http.read_timeout == 60
    assert config.http.connect_timeout == 5
    assert config.market_base_url == "http://127.0.0.1:8080"


def test_environment_variables_override_defaults(
    make_config: Callable[[str], Path],
) -> None:
    env = {
        "TEST_MARKET_BASE_URL": "http://10.0.0.8:8080",
        "TEST_STUB_BASE_URL": "http://10.0.0.10:9000",
        "ADMIN_USERNAME": "root-admin",
        "ADMIN_PASSWORD": "secret-pass",
        "TEST_DB_HOST": "10.0.0.9",
        "TEST_DB_PORT": "3307",
        "TEST_DB_PASSWORD": "secret",
    }
    config = load_config(path=make_config(), environ=env)

    assert config.market_base_url == "http://10.0.0.8:8080"
    assert config.stub_base_url == "http://10.0.0.10:9000"
    assert config.admin_username == "root-admin"
    assert config.admin_password == "secret-pass"
    assert config.db.host == "10.0.0.9"
    assert config.db.port == 3307
    assert config.db.password == "secret"


def test_unknown_environment_is_rejected(make_config: Callable[[str], Path]) -> None:
    with pytest.raises(ConfigError, match="未知环境"):
        load_config(env="nope", path=make_config())


def test_missing_required_field_is_rejected(make_config: Callable[[str], Path]) -> None:
    bad = BASE_YAML.replace('    name: "${TEST_DB_NAME:-campus_market_it}"\n', "")
    with pytest.raises(ConfigError, match="db.name"):
        load_config(path=make_config(bad))


def test_environment_can_be_selected_from_os(
    make_config: Callable[[str], Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_TEST_ENV", "server")
    config = load_config(path=make_config())
    assert config.env == "server"
