from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Настройки приложения.
    """

    # Строка подключения к БД
    DATABASE_URL: str

    # Настройки HTTP
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000

    # Ретраи подключения к БД на старте
    DB_CONNECT_RETRIES: int = 30
    DB_CONNECT_RETRY_DELAY_SEC: float = 1.0

    # JWT-настройки
    JWT_SECRET: str = "change_me"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRES_HOURS: int = 48

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
