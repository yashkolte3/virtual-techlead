"""FastAPI dependencies for authentication."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import decode_access_token
from app.config import settings
from app.database import get_db
from app.models.user import User

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve the current user from the JWT bearer token.

    In DEV_MODE with no token, returns or creates a default dev user.
    """
    # DEV_MODE: allow unauthenticated access with a default user
    if settings.DEV_MODE and credentials is None:
        return await _get_or_create_dev_user(db)

    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return user


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Like get_current_user but returns None instead of raising."""
    if credentials is None:
        if settings.DEV_MODE:
            return await _get_or_create_dev_user(db)
        return None
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


_DEV_USER_EMAIL = "dev@localhost"
_DEV_USER_ID = "dev-user-00000000-0000-0000-0000-000000000000"


async def _get_or_create_dev_user(db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.id == _DEV_USER_ID))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(id=_DEV_USER_ID, email=_DEV_USER_EMAIL, hashed_password="dev")
        db.add(user)
        await db.flush()
    return user
