from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Text, DateTime, Numeric, func


class Base(DeclarativeBase):
    pass


class Advertisement(Base):
    __tablename__ = "advertisements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # Заголовок
    title: Mapped[str] = mapped_column(String(200), nullable=False)

    # Описание
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Цена
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    # Автор
    author: Mapped[str] = mapped_column(String(100), nullable=False)

    # Дата создания
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )