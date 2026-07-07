from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.core.dependencies import get_db, get_redis, get_current_user, require_role
from app.core.redis_client import get_redis
from app.core.dependencies import require_roles
from app.models.user import User, UserRole
from app.schemas.analytics import DashboardKPIs, DriverPerformance, DeliveryTrendReport
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardKPIs)
async def get_dashboard(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(require_roles(UserRole.admin)),
):
    service = AnalyticsService(db, redis)
    return await service.get_dashboard()


@router.get("/drivers", response_model=list[DriverPerformance])
async def get_driver_performance(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(require_roles(UserRole.admin)),
):
    service = AnalyticsService(db, redis)
    return await service.get_driver_performance()


@router.get("/deliveries", response_model=DeliveryTrendReport)
async def get_delivery_trends(
    days: int = Query(14, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    current_user: User = Depends(require_roles(UserRole.admin)),
):
    service = AnalyticsService(db, redis)
    return await service.get_delivery_trends(days)
