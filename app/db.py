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
    pool_pre_ping=True,
)

# Фабрика async-сессий
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency для FastAPI: выдаёт сессию БД на время запроса.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db_with_retries() -> None:
    """
    На старте контейнера БД может быть ещё не готова.
    Пробуем подключиться несколько раз и затем создаём таблицы.
    """
    last_exc: Exception | None = None

    for _ in range(settings.DB_CONNECT_RETRIES):
        try:
            async with engine.begin() as conn:
                # Проверяем соединение
                await conn.execute(text("SELECT 1"))
                # Создаём таблицы
                await conn.run_sync(Base.metadata.create_all)
            return
        except Exception as exc:
            last_exc = exc
            await asyncio.sleep(settings.DB_CONNECT_RETRY_DELAY_SEC)

    raise RuntimeError(f"DB connection failed after retries: {last_exc}")
