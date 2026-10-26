from datetime import timedelta, timezone
from zoneinfo import ZoneInfo
from pydantic_settings import BaseSettings, SettingsConfigDict

MOSCOW = timezone(timedelta(hours=3))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    backend_port: int = 8000
    database_url: str = "sqlite:///./data/app.db"
    mocks_base_url: str = "http://127.0.0.1:8001"
    mocks_service_token: str = "demo-service-token"

    as_of_date: str = "2026-10-21"
    bank_timezone: str = "Europe/Moscow"

    default_user_id: str = "user-731"
    default_organization_id: str = "org-1842"
    default_session_id: str = "session-501"
    # В Docker: сидить gap-сценарий только если база ещё пустая (не сбрасывать заявки на рестарте)
    demo_reset_on_start: bool = False

    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost",
        "http://127.0.0.1",
        "http://localhost:80",
        "http://127.0.0.1:80",
    ]


settings = Settings()
