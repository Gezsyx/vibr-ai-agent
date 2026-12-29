
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Vibr AI Assistant"
    APP_ENV: str = "development"

    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    NINE_ROUTER_API_KEY: str
    NINE_ROUTER_BASE_URL: str = "https://9router.com/v1"

    LLM_MODEL: str

    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2048
    LLM_TIMEOUT: int = 60

    DATABASE_URL: str

    # Internal authentication
    INTERNAL_API_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
