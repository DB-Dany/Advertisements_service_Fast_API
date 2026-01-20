from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, update, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Advertisement


async def create_advertisement(session: AsyncSession, *, data: dict) -> Advertisement:
    ad = Advertisement(**data)
    session.add(ad)
    await session.commit()
    await session.refresh(ad)
    return ad


async def get_advertisement_by_id(session: AsyncSession, ad_id: int) -> Optional[Advertisement]:
    return await session.get(Advertisement, ad_id)


async def delete_advertisement(session: AsyncSession, ad_id: int) -> bool:
    ad = await session.get(Advertisement, ad_id)
    if not ad:
        return False
    await session.delete(ad)
    await session.commit()
    return True


async def update_advertisement(session: AsyncSession, ad_id: int, patch_data: dict) -> Optional[Advertisement]:
    ad = await session.get(Advertisement, ad_id)
    if not ad:
        return None

    for k, v in patch_data.items():
        setattr(ad, k, v)

    await session.commit()
    await session.refresh(ad)
    return ad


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
):
    """
    Поиск по полям через query-параметры.
    """
    filters = []

    if title:
        filters.append(Advertisement.title.ilike(f"%{title}%"))
    if description:
        filters.append(Advertisement.description.ilike(f"%{description}%"))
    if author:
        filters.append(Advertisement.author.ilike(f"%{author}%"))

    if price_min is not None:
        filters.append(Advertisement.price >= price_min)
    if price_max is not None:
        filters.append(Advertisement.price <= price_max)

    if created_from is not None:
        filters.append(Advertisement.created_at >= created_from)
    if created_to is not None:
        filters.append(Advertisement.created_at <= created_to)

    stmt = select(Advertisement).order_by(Advertisement.created_at.desc())

    if filters:
        stmt = stmt.where(and_(*filters))

    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    stmt = stmt.limit(limit).offset(offset)

    res = await session.execute(stmt)
    return res.scalars().all()
