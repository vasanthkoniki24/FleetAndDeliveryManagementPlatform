import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.core.database import get_async_session
from app.core.redis_client import get_redis
from app.core.dependencies import get_current_user, require_roles
from app.models.user import User, UserRole
from app.schemas.tracking import LocationPush, TrackingLocationOut
from app.services.tracking_service import TrackingService

router = APIRouter(prefix="/tracking", tags=["Tracking"])


@router.post("/location", response_model=TrackingLocationOut, status_code=status.HTTP_201_CREATED)
async def push_location(
    payload: LocationPush,
    db: AsyncSession = Depends(get_async_session),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(require_roles(UserRole.driver)),
):
    service = TrackingService(db, redis)
    return await service.push_location(user_id=current_user.id, data=payload)


@router.get("/{delivery_id}", response_model=list[TrackingLocationOut])
async def get_location_history(
    delivery_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(get_current_user),
):
    service = TrackingService(db, redis)
    return await service.get_location_history(delivery_id)


@router.get("/{delivery_id}/latest", response_model=TrackingLocationOut)
async def get_latest_location(
    delivery_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_session),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(get_current_user),
):
    service = TrackingService(db, redis)
    return await service.get_latest_location(delivery_id)
