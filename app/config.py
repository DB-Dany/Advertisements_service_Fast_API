from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str

    # Параметры приложения
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    # Настройки таблиц
    DB_CONNECT_RETRIES: int = 30
    DB_CONNECT_RETRY_DELAY_SEC: float = 1.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()