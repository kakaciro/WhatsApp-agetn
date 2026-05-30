from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://whatsapp:whatsapp@localhost:5432/whatsapp"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Baileys Sidecar
    baileys_sidecar_url: str = "http://localhost:3001"

    # API Auth
    api_bearer_token: str = "change-me-to-a-secure-token"
    webhook_secret: str = ""

    # CORS
    cors_allowed_origins: list[str] = []

    # Outreach
    outreach_default_delay_ms: int = 5000
    outreach_max_daily_sends: int = 500
    outreach_respect_opt_out: bool = True

    # WebSocket
    ws_heartbeat_interval: int = 30

    # Cloud API (future use)
    whatsapp_cloud_api_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_business_account_id: str = ""
    whatsapp_app_secret: str = ""
    whatsapp_api_version: str = "v21.0"

    # Debug / Docs
    debug: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
