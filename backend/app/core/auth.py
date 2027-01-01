"""JWT authentication and user management."""

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.database import database, users_table

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a hash."""
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: str) -> str:
    """Create a signed JWT access token."""
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.jwt_expire_minutes
    )
    payload = {
        "sub": user_id,
        "exp": expires,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> str | None:
    """Decode a JWT token, returning the user ID or None."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        return payload.get("sub")
    except JWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> dict | None:
    """Extract current user from JWT bearer token.

    Returns None if no token is provided (allows anonymous access).
    Raises 401 if token is invalid.
    """
    if credentials is None:
        return None

    user_id = decode_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    row = await database.fetch_one(
        users_table.select().where(users_table.c.id == user_id)
    )
    if not row or not row["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    return dict(row._mapping)


async def require_user(
    user: dict | None = Depends(get_current_user),
) -> dict:
    """Require authentication — raises 401 if not logged in."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return user


async def register_user(email: str, username: str, password: str) -> dict:
    """Create a new user account."""
    # Check duplicates
    existing = await database.fetch_one(
        users_table.select().where(
            (users_table.c.email == email) | (users_table.c.username == username)
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username already taken",
        )

    user_id = uuid.uuid4().hex[:12]
    hashed = hash_password(password)

    await database.execute(
        users_table.insert().values(
            id=user_id,
            email=email,
            username=username,
            hashed_password=hashed,
        )
    )

    return {"id": user_id, "email": email, "username": username}


async def authenticate_user(email: str, password: str) -> dict | None:
    """Authenticate a user by email and password."""
    row = await database.fetch_one(
        users_table.select().where(users_table.c.email == email)
    )
    if not row:
        return None
    if not verify_password(password, row["hashed_password"]):
        return None
    if not row["is_active"]:
        return None
    return dict(row._mapping)
