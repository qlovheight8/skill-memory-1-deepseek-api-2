from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "script-copywriter"
    app_env: str = "development"
    app_debug: bool = False
    app_api_key: str | None = Field(default=None, repr=False)
    require_api_key: bool = False
    log_level: str = "INFO"

    database_url: str = "sqlite:///./script_copywriter.db"

    deepseek_api_key: str | None = Field(default=None, repr=False)
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    deepseek_timeout_seconds: float = 30.0
    deepseek_max_retries: int = 2

    web_search_provider: str = "disabled"
    web_search_timeout_seconds: float = 10.0

    baidu_qianfan_bearer_token: str | None = Field(default=None, repr=False)
    baidu_qianfan_search_endpoint: str = (
        "https://qianfan.baidubce.com/v2/ai_search/web_search"
    )
    baidu_qianfan_search_source: str = "baidu_search_v2"
    baidu_qianfan_resource_type_filter: str = "web"


@lru_cache
def get_settings() -> Settings:
    return Settings()
