import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from redis.asyncio import Redis

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.exceptions import (
    ConflictException,
    NotFoundException,
    UnauthorizedException,
    ForbiddenException,
)
from app.models.user import User
from app.schemas.auth import RegisterRequest, LoginRequest, TokenResponse
from app.services.cache_service import CacheService


class AuthService:
    def __init__(self, session: AsyncSession, redis: Redis) -> None:
        self._session = session
        self._redis = redis
        self._cache = CacheService(redis)

    def _refresh_blacklist_key(self, jti: str) -> str:
        return f"blacklist:token:{jti}"

    def _access_blacklist_key(self, jti: str) -> str:
        return f"blacklist:access:{jti}"

    async def _get_user_by_email(self, email: str) -> User | None:
        result = await self._session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def _get_user_by_id(self, user_id: str) -> User | None:
        result = await self._session.execute(
            select(User).where(User.id == uuid.UUID(user_id))
        )
        return result.scalar_one_or_none()

    async def register(self, data: RegisterRequest) -> User:
        existing = await self._get_user_by_email(data.email)
        if existing:
            raise ConflictException(f"Email '{data.email}' is already registered")

        user = User(
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            role=data.role,
        )
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self._get_user_by_email(data.email)
        if not user:
            raise NotFoundException("No account found with this email address")

        if not verify_password(data.password, user.hashed_password):
            raise UnauthorizedException("Incorrect password")

        if not user.is_active:
            raise ForbiddenException("Your account has been deactivated")

        token_data = {"sub": str(user.id), "role": user.role}

        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        refresh_payload = decode_token(refresh_token)
        if refresh_payload and (jti := refresh_payload.get("jti")):
            ttl = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400
            await self._cache.set(self._refresh_blacklist_key(jti), "valid", ttl=ttl)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token)
        if not payload:
            raise UnauthorizedException("Invalid or expired refresh token")

        if payload.get("type") != "refresh":
            raise UnauthorizedException("Token is not a refresh token")

        jti = payload.get("jti")
        if not jti:
            raise UnauthorizedException("Malformed token: missing jti")

        cached = await self._cache.get(self._refresh_blacklist_key(jti))
        if cached != "valid":
            raise UnauthorizedException("Refresh token has been revoked or expired")

        user_id: str = payload.get("sub", "")
        user = await self._get_user_by_id(user_id)
        if not user:
            raise NotFoundException("User account no longer exists")

        if not user.is_active:
            raise ForbiddenException("Your account has been deactivated")

        # Revoke old refresh token
        await self._cache.delete(self._refresh_blacklist_key(jti))

        token_data = {"sub": str(user.id), "role": user.role}
        new_access = create_access_token(token_data)
        new_refresh = create_refresh_token(token_data)

        new_payload = decode_token(new_refresh)
        if new_payload and (new_jti := new_payload.get("jti")):
            ttl = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400
            await self._cache.set(self._refresh_blacklist_key(new_jti), "valid", ttl=ttl)

        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
        )

    async def logout(self, refresh_token: str, access_token: str | None = None) -> None:
        # Revoke refresh token
        refresh_payload = decode_token(refresh_token)
        if refresh_payload:
            refresh_jti = refresh_payload.get("jti")
            if refresh_jti:
                await self._cache.delete(self._refresh_blacklist_key(refresh_jti))

        # Revoke access token (the one currently being used to call /logout)
        if access_token:
            access_payload = decode_token(access_token)
            if access_payload:
                access_jti = access_payload.get("jti")
                access_exp = access_payload.get("exp")
                if access_jti and access_exp:
                    # Blacklist only until the token's natural expiry â€” no need to keep it longer
                    import time
                    remaining_ttl = max(int(access_exp - time.time()), 1)
                    await self._cache.set(
                        self._access_blacklist_key(access_jti),
                        "revoked",
                        ttl=remaining_ttl,
                    )
