from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Literal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
    Index,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# Группа пользователя
UserGroup = Literal["user", "admin"]


class Base(DeclarativeBase):
    """Базовый класс SQLAlchemy-моделей."""
    pass


class User(Base):
    """
    Таблица пользователей.
    """
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # username уникальный
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    # bcrypt-хеш пароля
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    # группа пользователя: "user" или "admin"
    group: Mapped[str] = mapped_column(String(16), nullable=False, default="user")

    # дата создания пользователя
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # связь 1:N с объявлениями
    advertisements: Mapped[list["Advertisement"]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan",
    )


class Advertisement(Base):
    """
    Таблица объявлений.
    """
    __tablename__ = "advertisements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # ORM-связь на пользователя
    author: Mapped[User] = relationship(back_populates="advertisements")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


# Индекс по дате создания
Index("idx_ads_created_at", Advertisement.created_at.desc())
