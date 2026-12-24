from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "LifeFlow"
    app_env: str = "development"
    app_debug: bool = True

    database_user: str = "postgres"
    database_password: str = ""
    database_host: str = "localhost"
    database_port: int = 5432
    database_name: str = "lifeflow_db"

    secret_key: str = ""

    # OpenAI configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"

    # MCP configuration
    mcp_server_url: str = "http://127.0.0.1:8001/mcp"

    app_timezone: str = "UTC"

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/calendar/callback"
    session_secret_key: str = ""
    token_encryption_key: str = ""
    google_calendar_email: str = ""

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
