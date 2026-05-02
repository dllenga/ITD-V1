from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Market Signal Scanner"
    api_prefix: str = "/api"
    database_url: str = Field(
        default="postgresql+psycopg://market:market@localhost:5432/market_signal_scanner",
        alias="DATABASE_URL",
    )
    cors_origins: str = Field(default="http://localhost:3000", alias="CORS_ORIGINS")
    polygon_api_key: str | None = Field(default=None, alias="POLYGON_API_KEY")
    polygon_base_url: str = Field(default="https://api.polygon.io", alias="POLYGON_BASE_URL")
    news_api_key: str | None = Field(default=None, alias="NEWS_API_KEY")
    news_api_base_url: str = Field(default="https://newsapi.org/v2", alias="NEWS_API_BASE_URL")
    sec_user_agent: str = Field(
        default="MarketSignalScanner personal-use contact@example.com",
        alias="SEC_USER_AGENT",
    )
    scanner_cron_hour: int = Field(default=22, alias="SCANNER_CRON_HOUR")
    scanner_cron_minute: int = Field(default=30, alias="SCANNER_CRON_MINUTE")
    auto_start_scheduler: bool = Field(default=True, alias="AUTO_START_SCHEDULER")
    allow_demo_data: bool = Field(default=True, alias="ALLOW_DEMO_DATA")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
