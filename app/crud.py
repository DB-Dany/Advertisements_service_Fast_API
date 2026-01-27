from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import User, Advertisement


# -----------------------
# USERS
# -----------------------
async def get_user_by_id(session: AsyncSession, user_id: int) -> Optional[User]:
    """Получить пользователя по id"""
    return await session.get(User, user_id)


async def get_user_by_username(session: AsyncSession, username: str) -> Optional[User]:
    """Получить пользователя по username"""
    res = await session.execute(select(User).where(User.username == username))
    return res.scalar_one_or_none()


async def list_users(session: AsyncSession, *, limit: int = 50, offset: int = 0) -> list[User]:
    """
    Список пользователей
    """
    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    res = await session.execute(
        select(User).order_by(User.id.asc()).limit(limit).offset(offset)
    )
    return list(res.scalars().all())


async def create_user(session: AsyncSession, *, username: str, password_hash: str, group: str) -> User:
    """Создать пользователя"""
    user = User(username=username, password_hash=password_hash, group=group)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def update_user(session: AsyncSession, user: User) -> User:
    """Сохранить изменения пользователя"""
    await session.commit()
    await session.refresh(user)
    return user


async def delete_user(session: AsyncSession, user: User) -> None:
    """Удалить пользователя и его объявления"""
    await session.delete(user)
    await session.commit()


# -----------------------
# ADS
# -----------------------
async def create_advertisement(session: AsyncSession, *, author_id: int, data: dict) -> Advertisement:
    """
    Создать объявление
    """
    ad = Advertisement(author_id=author_id, **data)
    session.add(ad)
    await session.commit()
    await session.refresh(ad)
    # Подгружаем автора для ответа
    await session.refresh(ad, attribute_names=["author"])
    return ad


async def get_advertisement_by_id(session: AsyncSession, ad_id: int) -> Optional[Advertisement]:
    """Получить объявление по id вместе с автором"""
    res = await session.execute(
        select(Advertisement)
        .options(selectinload(Advertisement.author))
        .where(Advertisement.id == ad_id)
    )
    return res.scalar_one_or_none()


async def update_advertisement(session: AsyncSession, ad: Advertisement) -> Advertisement:
    """Сохранить изменения объявления"""
    await session.commit()
    await session.refresh(ad)
    await session.refresh(ad, attribute_names=["author"])
    return ad


async def delete_advertisement(session: AsyncSession, ad: Advertisement) -> None:
    """Удалить объявление"""
    await session.delete(ad)
    await session.commit()


async def search_advertisements(
    session: AsyncSession,
    *,
    title: Optional[str] = None,
    description: Optional[str] = None,
    author: Optional[str] = None,
    price_min: Optional[Decimal] = None,
    price_max: Optional[Decimal] = None,
    created_from: Optional[datetime] = None,
    created_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Advertisement]:
    """
    Поиск объявлений по query string.
    - title/description: частичное совпадение
    - author: поиск по username автора
    - price_min/price_max: диапазон цены
    - created_from/created_to: диапазон дат
    - limit/offset: пагинация, чтобы не добавлять всё в память
    """
    filters = []

    if title:
        filters.append(Advertisement.title.ilike(f"%{title}%"))
    if description:
        filters.append(Advertisement.description.ilike(f"%{description}%"))
    if price_min is not None:
        filters.append(Advertisement.price >= price_min)
    if price_max is not None:
        filters.append(Advertisement.price <= price_max)
    if created_from is not None:
        filters.append(Advertisement.created_at >= created_from)
    if created_to is not None:
        filters.append(Advertisement.created_at <= created_to)

    stmt = (
        select(Advertisement)
        .options(selectinload(Advertisement.author))
        .order_by(Advertisement.created_at.desc())
    )

    # Поиск по автору
    if author:
        stmt = stmt.join(Advertisement.author).where(User.username.ilike(f"%{author}%"))

    if filters:
        stmt = stmt.where(and_(*filters))

    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    res = await session.execute(stmt.limit(limit).offset(offset))
    return list(res.scalars().all())