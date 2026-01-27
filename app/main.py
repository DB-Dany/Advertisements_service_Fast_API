from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.db import get_session, init_db_with_retries
from app import crud
from app.config import settings
from app.auth import hash_password, verify_password, create_token
from app.deps import get_current_user_optional, get_current_user, require_admin
from app.schemas import (
    LoginRequest,
    TokenResponse,
    UserCreate,
    UserUpdate,
    UserOut,
    AdvertisementCreate,
    AdvertisementUpdate,
    AdvertisementOut,
)

app = FastAPI(title="Advertisements Service", version="2.0.0")


@app.on_event("startup")
async def startup() -> None:
    # Создаём таблицы и дожидаемся готовности БД
    await init_db_with_retries()


# -----------------------
# LOGIN (POST /login)
# -----------------------
@app.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_session),
):
    """
    Логин:
    - принимает username/password
    - возвращает JWT токен на 48 часов
    - неверные креды -> 401
    """
    user = await crud.get_user_by_username(session, payload.username)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_token(
        user_id=user.id,
        group=user.group,
        secret=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
        expires_hours=settings.JWT_EXPIRES_HOURS,
    )
    return TokenResponse(token=token)


# -----------------------
# USERS
# -----------------------

@app.get("/user", response_model=list[UserOut])
async def list_users(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
    _admin=Depends(require_admin),
):
    """
    Список пользователей
    """
    users = await crud.list_users(session, limit=limit, offset=offset)
    return users


@app.get("/user/{user_id}", response_model=UserOut)
async def get_user_by_id(
    user_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Получить пользователя по id
    """
    user = await crud.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.post("/user", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user_optional),
):
    """
    Создание пользователя
    Если group=admin, создать admin может только admin иначе 403
    """
    desired_group = payload.group or "user"

    if desired_group == "admin":
        # Не даём всем подряд создавать админов
        if not current_user or current_user.group != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    pw_hash = hash_password(payload.password)

    try:
        user = await crud.create_user(
            session,
            username=payload.username,
            password_hash=pw_hash,
            group=desired_group,
        )
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")

    return user


@app.patch("/user/{user_id}", response_model=UserOut)
async def patch_user(
    user_id: int,
    payload: UserUpdate,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
):
    """
    Обновление пользователя.
    Права:
    - user: может обновлять только себя и не может менять group
    - admin: может обновлять любого и может менять group
    """
    user = await crud.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Если не admin — разрешаем только редактирование самого себя
    if current_user.group != "admin" and current_user.id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    patch = payload.model_dump(exclude_unset=True)

    # Обычный user не имеет права менять group
    if current_user.group != "admin":
        patch.pop("group", None)

    if "username" in patch:
        user.username = patch["username"]

    if "password" in patch:
        user.password_hash = hash_password(patch["password"])

    if current_user.group == "admin" and "group" in patch and patch["group"]:
        user.group = patch["group"]

    try:
        user = await crud.update_user(session, user)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")

    return user


@app.delete("/user/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
):
    """
    Удаление пользователя
    Права:
    - user: может удалить только себя
    - admin: может удалить любого
    """
    user = await crud.get_user_by_id(session, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if current_user.group != "admin" and current_user.id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    await crud.delete_user(session, user)
    return None


# -----------------------
# ADVERTISEMENTS
# -----------------------

def to_ad_out(ad) -> AdvertisementOut:
    """Преобразуем ORM-модель объявления в схему ответа"""
    return AdvertisementOut(
        id=ad.id,
        title=ad.title,
        description=ad.description,
        price=ad.price,
        author=ad.author.username,
        created_at=ad.created_at,
    )


@app.post("/advertisement", response_model=AdvertisementOut, status_code=status.HTTP_201_CREATED)
async def create_advertisement(
    payload: AdvertisementCreate,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
):
    """
    Создание объявления
    """
    ad = await crud.create_advertisement(session, author_id=current_user.id, data=payload.model_dump())
    return to_ad_out(ad)


@app.get("/advertisement/{advertisement_id}", response_model=AdvertisementOut)
async def get_advertisement(
    advertisement_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Получение объявления по id.
    """
    ad = await crud.get_advertisement_by_id(session, advertisement_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")
    return to_ad_out(ad)


@app.patch("/advertisement/{advertisement_id}", response_model=AdvertisementOut)
async def patch_advertisement(
    advertisement_id: int,
    payload: AdvertisementUpdate,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
):
    """
    Обновление объявления
    """
    patch = payload.model_dump(exclude_unset=True)
    if not patch:
        raise HTTPException(status_code=400, detail="No fields to update")

    ad = await crud.get_advertisement_by_id(session, advertisement_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    if current_user.group != "admin" and ad.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    if "title" in patch:
        ad.title = patch["title"]
    if "description" in patch:
        ad.description = patch["description"]
    if "price" in patch:
        ad.price = patch["price"]

    ad = await crud.update_advertisement(session, ad)
    return to_ad_out(ad)


@app.delete("/advertisement/{advertisement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_advertisement(
    advertisement_id: int,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
):
    """
    Удаление объявления
    """
    ad = await crud.get_advertisement_by_id(session, advertisement_id)
    if not ad:
        raise HTTPException(status_code=404, detail="Advertisement not found")

    if current_user.group != "admin" and ad.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")

    await crud.delete_advertisement(session, ad)
    return None


@app.get("/advertisement", response_model=list[AdvertisementOut])
async def search_advertisements(
    title: Optional[str] = Query(None),
    description: Optional[str] = Query(None),
    author: Optional[str] = Query(None),
    price_min: Optional[Decimal] = Query(None, gt=0),
    price_max: Optional[Decimal] = Query(None, gt=0),
    created_from: Optional[datetime] = Query(None),
    created_to: Optional[datetime] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
):
    """
    Поиск объявлений по полям
    """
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
    return [to_ad_out(a) for a in ads]