
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.safeye.database.models import User
from src.safeye.database.sql_database import get_db


ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / ".env")

JWT_SECRET = os.getenv("SAFEYE_JWT_SECRET")
JWT_ALGORITHM = "HS256"
TOKEN_MINUTES = 60

if not JWT_SECRET or len(JWT_SECRET) < 32:
    raise RuntimeError(
        "SAFEYE_JWT_SECRET must be at least 32 characters."
    )

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")

    salt = secrets.token_bytes(16)

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600_000,
    )

    return f"pbkdf2_sha256$600000${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, rounds, salt_hex, expected_hex = stored.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        iterations = int(rounds)

        if iterations < 100_000 or iterations > 2_000_000:
            return False

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            iterations,
        )

        return hmac.compare_digest(
            actual, bytes.fromhex(expected_hex)
        )

    except (ValueError, TypeError):
        return False


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)

    return jwt.encode(
        {
            "sub": user.id,
            "iat": now,
            "exp": now + timedelta(minutes=TOKEN_MINUTES),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise error

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat"]},
        )
        user_id = payload["sub"]

    except (jwt.InvalidTokenError, KeyError):
        raise error

    user = db.get(User, user_id)

    if user is None or not user.active:
        raise error

    return user
