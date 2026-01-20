from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session, init_db_with_retries
from app.schemas import AdvertisementCreate, AdvertisementUpdate, AdvertisementOut
from app import crud

app = FastAPI(title="Advertisements Service", version="1.0.0")


@app.on_event("startup")
async def startup() -> None:
    # Создаём таблицы и ждём готовность БД
    await init_db_with_retries()


@app.post("/advertisement", response_model=AdvertisementOut, status_code=status.HTTP_201_CREATED)
async def create_advertisement(
    payload: AdvertisementCreate,
    session: AsyncSession = Depends(get_session),
):
    ad = await crud.create_advertisement(session, data=payload.model_dump())
    return ad


@app.get("/advertisement/{advertisement_id}", response_model=AdvertisementOut)
async def get_advertisement(
    advertisement_id: int,
    session: AsyncSession = Depends(get_session),
):
    ad = await crud.get_advertisement_by_id(session, advertisement_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return ad


@app.patch("/advertisement/{advertisement_id}", response_model=AdvertisementOut)
async def patch_advertisement(
    advertisement_id: int,
    payload: AdvertisementUpdate,
    session: AsyncSession = Depends(get_session),
):
    patch_data = payload.model_dump(exclude_unset=True)

    # Если пользователь прислал пустой PATCH
    if not patch_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    ad = await crud.update_advertisement(session, advertisement_id, patch_data)
    if not ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return ad


@app.delete("/advertisement/{advertisement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_advertisement(
    advertisement_id: int,
    session: AsyncSession = Depends(get_session),
):
    ok = await crud.delete_advertisement(session, advertisement_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return None


@app.get("/advertisement", response_model=list[AdvertisementOut])
async def search_advertisements(
    title: Optional[str] = Query(None, description="Поиск по заголовку (частичное совпадение)"),
    description: Optional[str] = Query(None, description="Поиск по описанию (частичное совпадение)"),
    author: Optional[str] = Query(None, description="Поиск по автору (частичное совпадение)"),
    price_min: Optional[Decimal] = Query(None, gt=0),
    price_max: Optional[Decimal] = Query(None, gt=0),
    created_from: Optional[datetime] = Query(None, description="ISO datetime, например 2026-01-20T10:00:00"),
    created_to: Optional[datetime] = Query(None, description="ISO datetime"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
):
    ads = await crud.search_advertisements(
        session,
        title=title,
        description=description,
        author=author,
        price_min=price_min,
        price_max=price_max,
        created_from=created_from,
        created_to=created_to,
        limit=limit,
        offset=offset,
    )
    return ads
