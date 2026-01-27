import asyncio
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text

from app.config import settings
from app.models import Base

# Создаём асинхронный движок
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,  # проверка соединения в пуле
)

# Фабрика асинхронных сессий
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency для FastAPI
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db_with_retries() -> None:
    """
    Делаем ретраи и создаём таблицы через чистый SQL
    """
    last_exc: Exception | None = None

    ddl_statements = [
        # Таблица пользователей
        """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(64) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            "group" VARCHAR(16) NOT NULL DEFAULT 'user',
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT chk_users_group CHECK ("group" IN ('user', 'admin'))
        );
        """,
        # Таблица объявлений
        """
        CREATE TABLE IF NOT EXISTS advertisements (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            description TEXT NOT NULL,
            price NUMERIC(12,2) NOT NULL,
            author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );
        """,
        # Индексы
        """CREATE INDEX IF NOT EXISTS ix_users_username ON users (username);""",
        """CREATE INDEX IF NOT EXISTS ix_ads_author_id ON advertisements (author_id);""",
        """CREATE INDEX IF NOT EXISTS idx_ads_created_at ON advertisements (created_at DESC);""",
    ]

    for _ in range(settings.DB_CONNECT_RETRIES):
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
                for stmt in ddl_statements:
                    await conn.execute(text(stmt))
            return
        except Exception as exc:
            last_exc = exc
            await asyncio.sleep(settings.DB_CONNECT_RETRY_DELAY_SEC)

    raise RuntimeError(f"DB connection failed after retries: {last_exc}")