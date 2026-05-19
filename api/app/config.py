from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql+asyncpg://postgres:postgres@postgres:5432/aitest"
    redis_url: str = "redis://redis:6379/0"
    jwt_secret: str = "change-me-min-32-chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    llm_provider: str = "anthropic"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    local_llm_url: str = "http://localhost:11434/v1"
    local_llm_model: str = "llama3.1"
    nine_router_api_key: str = ""
    nine_router_base_url: str = "http://localhost:20128/v1"
    nine_router_model: str = "kr/claude-sonnet-4.5"
    artifact_storage: str = "local"
    artifact_local_path: str = "/app/artifacts"
    s3_endpoint: str = ""
    s3_bucket: str = ""
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = "us-east-1"

    # Rate limiting
    rate_limit_per_minute: int = 100
    sentry_dsn: str = ""
    otel_enabled: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
