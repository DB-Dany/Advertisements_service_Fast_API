from __future__ import annotations

from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
import jwt as pyjwt

from app.config import settings
from app.db import get_session
from app import crud
from app.auth import parse_bearer_token, decode_token


async def get_current_user_optional(
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """
    "Опциональная" аутентификация:
    - если токена нет -> None
    - если токен есть, но неверный/просрочен -> 401
    """
    token = parse_bearer_token(request.headers.get("Authorization"))
    if not token:
        return None

    try:
        payload = decode_token(token, secret=settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
        user_id = int(payload["sub"])
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except pyjwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user = await crud.get_user_by_id(session, user_id)
    if not user:
        # Токен валиден по подписи, но пользователь мог быть удалён
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    return user


async def get_current_user(user=Depends(get_current_user_optional)):
    """
    Обязательная аутентификация:
    - если токена нет -> 401
    """
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authorization required")
    return user


def require_admin(user=Depends(get_current_user)):
    """
    Проверка прав администратора.
    Если не admin -> 403
    """
    if user.group != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user