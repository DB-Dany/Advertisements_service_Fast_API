from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional, Literal

from pydantic import BaseModel, Field, ConfigDict


# -----------------------
# AUTH
# -----------------------
class LoginRequest(BaseModel):
    """Тело запроса для POST /login."""
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Ответ POST /login: JWT токен."""
    token: str


# -----------------------
# USERS
# -----------------------
class UserCreate(BaseModel):
    """
    Создание пользователя.
    """
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=6, max_length=128)
    group: Optional[Literal["user", "admin"]] = None


class UserUpdate(BaseModel):
    """PATCH пользователя"""
    username: Optional[str] = Field(None, min_length=1, max_length=64)
    password: Optional[str] = Field(None, min_length=6, max_length=128)
    group: Optional[Literal["user", "admin"]] = None


class UserOut(BaseModel):
    """Ответ пользователю"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    group: str
    created_at: datetime


# -----------------------
# ADVERTISEMENTS
# -----------------------
class AdvertisementCreate(BaseModel):
    """Создание объявления"""
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    price: Decimal = Field(..., gt=0)


class AdvertisementUpdate(BaseModel):
    """PATCH объявления"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=1)
    price: Optional[Decimal] = Field(None, gt=0)


class AdvertisementOut(BaseModel):
    """
    Ответ по объявлению
    """
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    price: Decimal
    author: str
    created_at: datetime