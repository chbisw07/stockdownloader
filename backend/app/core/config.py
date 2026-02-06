from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STOCKDL_", env_file=".env", extra="ignore")

    app_name: str = "Stock Downloader"

    # SQLite DB (local)
    sqlite_path: str = "./data/app.db"

    # Timezone policy: strict IST for user inputs/semantics.
    tz_name: str = "Asia/Kolkata"

    # Default exchange when ambiguous
    default_exchange: str = "NSE"  # NSE | BSE


settings = Settings()
