from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional, Any

import bcrypt
import jwt


def hash_password(password: str) -> str:
    """
    Хешируем пароль через bcrypt
    """
    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return pw_hash.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяем пароль по bcrypt-хешу"""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_token(*, user_id: int, group: str, secret: str, algorithm: str, expires_hours: int) -> str:
    """
    Создаём JWT-токен
    """
    now = datetime.now(tz=timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),  # subject = id пользователя
        "grp": group,         # группа пользователя (user/admin)
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=expires_hours)).timestamp()),
    }
    token = jwt.encode(payload, secret, algorithm=algorithm)
    return token.decode("utf-8") if isinstance(token, bytes) else token


def parse_bearer_token(auth_header: Optional[str]) -> Optional[str]:
    """
    Достаём токен из заголовка Authorization
    """
    if not auth_header:
        return None
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]


def decode_token(token: str, *, secret: str, algorithm: str) -> dict[str, Any]:
    """Декодирование JWT"""
    return jwt.decode(token, secret, algorithms=[algorithm])