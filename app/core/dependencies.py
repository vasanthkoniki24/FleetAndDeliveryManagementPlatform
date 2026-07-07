import uuid
from datetime import date
from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from redis.asyncio import Redis

from app.core.database import get_async_session
from app.core.redis_client import get_redis_client
from app.core.security import decode_token
from app.core.exceptions import UnauthorizedException, ForbiddenException
from app.models.user import User
from app.services.cache_service import CacheService

bearer_scheme = HTTPBearer(
    scheme_name="BearerAuth",
    description="Enter your JWT access token",
    auto_error=False,
)


async def get_db() -> AsyncSession:
    async for session in get_async_session():
        yield session


async def get_redis() -> Redis:
    return await get_redis_client()


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> User:
    if not credentials or not credentials.credentials:
        raise UnauthorizedException("Authorization token is missing")

    token = credentials.credentials

    payload = decode_token(token)
    if not payload:
        raise UnauthorizedException("Token is invalid or has expired")

    if payload.get("type") != "access":
        raise UnauthorizedException("Token is not an access token")

    jti = payload.get("jti")
    if jti:
        cache = CacheService(redis)
        blacklisted = await cache.exists(f"blacklist:access:{jti}")
        if blacklisted:
            raise UnauthorizedException("Token has been revoked")

    user_id_str: str = payload.get("sub", "")
    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise UnauthorizedException("Malformed token: invalid user ID")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise UnauthorizedException("User account not found")

    if not user.is_active:
        raise ForbiddenException("Your account has been deactivated")

    return user


def require_role(*roles: str):
    """
    Returns a FastAPI dependency FUNCTION (not a Depends object).
    Correct usage:
        # As a route dependency list:
        dependencies=[Depends(require_role("admin"))]

        # As a parameter dependency:
        current_user: User = Depends(require_role("admin", "dispatcher"))
    """
    async def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in roles:
            raise ForbiddenException(
                f"This action requires one of the following roles: {', '.join(roles)}"
            )
        return current_user
    # Return the function itself — caller wraps with Depends()
    return role_checker


# Alias for Account 2+ code that uses require_roles (plural)
require_roles = require_role


class CommonQueryParams:
    def __init__(
        self,
        skip: int = Query(default=0, ge=0, description="Number of records to skip"),
        limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
        search: str | None = Query(default=None, description="Search term"),
        status: str | None = Query(default=None, description="Filter by status"),
        priority: str | None = Query(default=None, description="Filter by priority"),
        date_from: date | None = Query(default=None, description="Start date filter"),
        date_to: date | None = Query(default=None, description="End date filter"),
    ) -> None:
        self.skip = skip
        self.limit = limit
        self.search = search
        self.status = status
        self.priority = priority
        self.date_from = date_from
        self.date_to = date_to