"""环境配置，全部通过环境变量或 .env 注入，密钥不写进仓库。"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_port: int = 8000

    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_connect_timeout_seconds: float = 5.0
    llm_first_token_timeout_seconds: float = 20.0
    llm_read_timeout_seconds: float = 30.0
    llm_total_timeout_seconds: float = 60.0
    llm_copywriting_total_timeout_seconds: float = 30.0
    llm_price_advice_total_timeout_seconds: float = 20.0
    llm_negotiation_total_timeout_seconds: float = 20.0
    llm_max_tokens: int = 512

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "ai_reader"
    db_password: str = "change-me"
    db_name: str = "campus_market"

    redis_url: str = "redis://127.0.0.1:6379/0"
    sensitive_refresh_seconds: int = 60
    sse_heartbeat_seconds: float = 15.0

    jwt_secret: str = ""
    jwt_issuer: str = ""
    rate_limit_per_minute: int = 30
    daily_request_quota: int = 300
    global_daily_request_quota: int = 2000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
